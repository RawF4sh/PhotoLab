"""Registration invariants and generated-scene regressions for v2 only."""
import unittest
from unittest.mock import patch

import pytest

cv2 = pytest.importorskip("cv2")
import numpy as np
from PIL import Image

from autoedit.transfer import ai_transfer_v2_alignment as alignment


def scene(width=512, height=384, seed=72):
    rng = np.random.default_rng(seed)
    rgb = cv2.GaussianBlur(rng.integers(35, 185, (height, width, 3), dtype=np.uint8),
                           (0, 0), 1.)
    for _ in range(85):
        x = int(rng.integers(8, width - 8)); y = int(rng.integers(8, height - 8))
        color = tuple(int(c) for c in rng.integers(30, 210, 3))
        radius = int(rng.integers(3, 12))
        cv2.circle(rgb, (x, y), radius, color, -1, cv2.LINE_AA)
    cv2.putText(rgb, 'SOURCE 23', (width // 8, height // 2),
                cv2.FONT_HERSHEY_SIMPLEX, .8, (30, 45, 65), 2, cv2.LINE_AA)
    return rgb


class AlignmentTests(unittest.TestCase):
    def test_pixel_centres_and_rounded_axes(self):
        old, new = (517, 333), (1291, 832)
        matrix = alignment.resize_matrix(old, new)
        points = np.array([[-.5, -.5, 1.], [516.5, 332.5, 1.], [71., 119., 1.]])
        expected = (points[:, :2] + .5) * (np.array(new) / np.array(old)) - .5
        np.testing.assert_allclose((matrix @ points.T).T[:, :2], expected, atol=1e-12)
        np.testing.assert_allclose(alignment.resize_matrix(new, old) @ matrix,
                                   np.eye(3), atol=1e-12)

    def test_homography_lift_matches_full_coordinate_chain(self):
        low_source, low_ref = (1280, 853), (1280, 859)
        high_source, high_ref = (2528, 1685), (2528, 1696)
        matrix = np.array([[.994, .001, 3.9], [-.002, .993, -.2], [1e-7, -2e-7, 1.]])
        lifted = alignment.lift_homography(matrix, low_source, low_ref, high_source, high_ref)
        points = np.array([[0., 0., 1.], [1213., 817., 1.], [2527., 1695., 1.]])
        chain = alignment.resize_matrix(low_source, high_source) @ matrix @ alignment.resize_matrix(high_ref, low_ref)
        expected = (chain @ points.T).T
        actual = (lifted @ points.T).T
        np.testing.assert_allclose(actual[:, :2] / actual[:, 2:],
                                   expected[:, :2] / expected[:, 2:], atol=1e-10)
        # The half-pixel offset differs materially from origin-only scaling.
        naive = np.diag([high_source[0]/low_source[0], high_source[1]/low_source[1], 1.]) @ matrix @ np.diag([low_ref[0]/high_ref[0], low_ref[1]/high_ref[1], 1.])
        self.assertGreater(float(np.max(np.abs(lifted-naive))), .002)

    def test_same_frame_source_geometry_and_identity(self):
        rgb = scene()
        before = rgb.copy()
        image = Image.fromarray(rgb)
        result = alignment.prepare_pair(image, image)
        np.testing.assert_array_equal(result['source'], before)
        np.testing.assert_array_equal(np.asarray(image), before)
        mask = result['valid'] > .99
        self.assertLess(float(np.abs(result['aligned'].astype(float)-rgb)[mask].mean()), .15)
        self.assertGreater(float(result['confidence'][mask].mean()), .9)
        self.assertGreater(float(result['detail_confidence'][mask].mean()), .8)
        self.assertGreater(result['audit']['flow']['actual_jacobian_min'], .45)
        self.assertEqual(result['work_size'], (512, 384))

    def test_identical_rgb_with_invalid_border_cannot_invent_near_border_motion(self):
        rgb = scene(512,384)
        reference = rgb.copy()
        valid = np.ones(rgb.shape[:2],np.float32)
        valid[:3] = 0.; valid[-4:] = 0.; valid[:,:5] = 0.; valid[:,-2:] = 0.
        reference[valid == 0.] = 0
        flow,support,audit = alignment._refine(rgb,reference,valid)
        self.assertLess(float(np.linalg.norm(flow,axis=2).max()),.001)
        self.assertEqual(float(support[valid == 0.].max()),0.)
        self.assertLess(audit['actual_max_displacement_px'],.001)
        # End-to-end identity checks the actual reference sample, including
        # the valid band immediately next to the black invalid boundary.
        result = alignment.prepare_pair(Image.fromarray(rgb),Image.fromarray(rgb))
        selected = result['valid'] > .99
        self.assertLessEqual(int(np.abs(result['aligned'].astype(int)-rgb)[selected].max()),1)
        border = selected.copy(); border[24:-24,24:-24] = False
        self.assertLessEqual(int(np.abs(result['aligned'].astype(int)-rgb)[border].max()),1)

    def test_crop_and_exposure_are_registered_without_mirrored_borders(self):
        rgb = scene()
        crop = rgb[14:-10, 18:-12]
        target = np.clip(crop.astype(float)*1.18+9., 0, 255).astype(np.uint8)
        result = alignment.prepare_pair(Image.fromarray(rgb), Image.fromarray(target))
        # Output size follows source aspect; reference resolution caps its edge.
        self.assertEqual(result['work_size'], (482, 362))
        valid = result['valid'] > .99
        self.assertGreater(float(valid.mean()), .8)
        self.assertLess(float(valid.mean()), .97)
        expected = np.clip(result['source'].astype(float)*1.18+9., 0, 255)
        self.assertLess(float(np.abs(result['aligned'].astype(float)-expected)[valid].mean()), 4.)
        for key in ('confidence', 'detail_confidence'):
            self.assertEqual(float(result[key][~valid].max()), 0.)
            self.assertTrue(np.isfinite(result[key]).all())
            self.assertGreaterEqual(float(result[key].min()), 0.)
            self.assertLessEqual(float(result[key].max()), 1.)
        self.assertEqual(int(result['aligned'][~valid].max()), 0)

    def test_mirrored_and_unrelated_scene_are_rejected(self):
        rgb = scene()
        for target in (rgb[:, ::-1].copy(), scene(seed=113), np.zeros_like(rgb)):
            with self.subTest(kind=float(target.mean())):
                with self.assertRaises(alignment.grade.ReferenceMismatch):
                    alignment.prepare_pair(Image.fromarray(rgb), Image.fromarray(target))

    def test_flow_rejects_fold_and_large_shift(self):
        rgb = scene(160, 120)
        h, w = rgb.shape[:2]
        yy, xx = np.mgrid[:h, :w].astype(np.float32)
        folding = np.stack((-2.*xx + 160., np.zeros_like(yy)), axis=2)
        safe, determinant = alignment._topology(folding)
        self.assertFalse(safe.any()); self.assertLess(float(determinant.max()), 0.)
        class FakeDIS:
            def setUseSpatialPropagation(self, value): pass
            def calc(self, source, reference, initial):
                return np.full((h, w, 2), 20., np.float32)
        with patch.object(cv2, 'DISOpticalFlow_create', return_value=FakeDIS()):
            flow, support, audit = alignment._refine(rgb, rgb, np.ones((h, w), np.float32))
        self.assertEqual(float(np.abs(flow).max()), 0.)
        self.assertEqual(float(support.max()), 0.)
        self.assertEqual(audit['accepted_fraction'], 0.)

    def test_flow_failure_retains_tone_evidence(self):
        rgb = scene(320, 240)
        zeros = np.zeros(rgb.shape[:2], np.float32)
        flow = np.zeros((*zeros.shape, 2), np.float32)
        with patch.object(alignment, '_refine', return_value=(flow, zeros, {'method': 'fixture failed flow'})):
            result = alignment.prepare_pair(Image.fromarray(rgb), Image.fromarray(rgb))
        valid = result['valid'] > .99
        self.assertGreater(float(result['confidence'][valid].mean()), .9)
        self.assertFalse(result['detail_confidence'].any())
        np.testing.assert_array_equal(result['aligned'], result['global_aligned'])

    def test_work_cap_and_registration_sizes(self):
        rgb = scene(1603, 1091)
        image = Image.fromarray(rgb)
        result = alignment.prepare_pair(image, image, work_long=1501, refine=False)
        self.assertEqual(result['work_size'], (1501, 1022))
        self.assertEqual(result['audit']['registration_source_size'], [1280, 871])
        self.assertEqual(result['audit']['reference_work_size'], [1501, 1022])
        self.assertFalse(result['detail_confidence'].any())
        for kwargs in ({'work_long':float('nan')}, {'max_work_long':0}, {'work_long':True}):
            with self.assertRaises(ValueError):
                alignment.prepare_pair(image, image, **kwargs)

    def test_verified_resize_fallback_corrects_legacy_origin_scaling(self):
        source, reference = scene(), scene(510, 384)
        def fallback(src, ref):
            h, w = src.shape[:2]; rh, rw = ref.shape[:2]
            resized = cv2.resize(ref, (w, h))
            ones = np.ones((h, w), np.float32)
            return resized, ones, ones, {'method':'verified_same_frame_resize',
                'matrix_work':np.diag([w/rw,h/rh,1.]).tolist()}
        with patch.object(alignment.grade, '_align', side_effect=fallback):
            result = alignment.prepare_pair(Image.fromarray(source), Image.fromarray(reference), refine=False)
        record = result['audit']
        self.assertTrue(record['registration']['resize_pixel_centres_corrected'])
        np.testing.assert_allclose(record['matrix_work'],
            alignment.resize_matrix(record['reference_work_size'], record['work_size']), atol=1e-12)

    def test_log_flow_input_is_exposure_invariant(self):
        rgb = scene().astype(np.float32)/255.
        linear = np.where(rgb <= .04045, rgb/12.92, ((rgb+.055)/1.055)**2.4)
        lifted = linear*1.7
        lifted = np.where(lifted <= .0031308, lifted*12.92, 1.055*lifted**(1/2.4)-.055)
        original = (rgb*255.+.5).astype(np.uint8)
        target = np.clip(lifted*255.+.5,0,255).astype(np.uint8)
        a, b = alignment._flow_gray(original), alignment._flow_gray(target)
        self.assertLess(float(np.abs(a.astype(float)-b)[15:-15,15:-15].mean()), 1.)


class RestorationSupportTests(unittest.TestCase):
    def fixture(self, damaged=False):
        source = scene(512,384)
        reference = source.copy()
        face = np.zeros(source.shape[:2],np.float32)
        face[115:265,180:310] = 1.
        if damaged:
            source[120:260,243:246] = 250
        valid = np.ones(face.shape,np.float32)
        confidence = np.full(face.shape,.85,np.float32)
        confidence[120:260,240:250] = 0.
        pair = {'source':source,'global_aligned':reference,'aligned':reference.copy(),
                'valid':valid,'global_valid':valid,'global_confidence':confidence,
                'detail_confidence':confidence*.3}
        return pair, {'face':face}

    def test_damaged_face_receives_coherent_global_support(self):
        pair,masks = self.fixture(damaged=True)
        confidence,audit = alignment.restoration_support(pair,masks)
        self.assertEqual(audit['accepted_faces'],1)
        self.assertEqual(audit['reference_key'],'global_aligned')
        self.assertFalse(audit['local_flow_used'])
        self.assertGreater(float(confidence[135:245,200:290].min()),.999)
        # The function never repairs or changes either source or reference.
        self.assertTrue(np.all(pair['source'][130:250,244] == 250))

    def test_changed_face_shape_abstains_despite_matching_boundary_ring(self):
        pair,masks = self.fixture()
        pair['global_aligned'][115:265,180:310] = scene(130,150,seed=199)
        confidence,audit = alignment.restoration_support(pair,masks)
        self.assertEqual(audit['accepted_faces'],0)
        self.assertEqual(audit['abstained_faces'],1)
        self.assertLess(float(confidence[135:245,200:290].max()),.001)

    def test_large_local_geometry_shift_abstains(self):
        pair,masks = self.fixture()
        pair['global_aligned'][115:265,180:310] = pair['source'][115:265,210:340]
        confidence,audit = alignment.restoration_support(pair,masks)
        self.assertEqual(audit['accepted_faces'],0)
        self.assertLess(float(confidence[135:245,200:290].max()),.001)

    def test_identical_face_does_not_override_failed_surrounding_geometry(self):
        pair,masks = self.fixture()
        changed = scene(512,384,seed=201)
        changed[115:265,180:310] = pair['source'][115:265,180:310]
        pair['global_aligned'] = changed
        confidence,audit = alignment.restoration_support(pair,masks)
        self.assertEqual(audit['accepted_faces'],0)
        self.assertLess(audit['faces'][0]['boundary_ring_correlation'],.55)

    def test_invalid_border_stays_zero_and_incomplete_face_abstains(self):
        pair,masks = self.fixture()
        pair['global_valid'][115:265,180:200] = 0.
        confidence,audit = alignment.restoration_support(pair,masks)
        self.assertEqual(audit['accepted_faces'],0)
        self.assertEqual(float(confidence[115:265,180:200].max()),0.)


def _as_functions(*classes):
    """tests/run_all.py collects plain test_* functions, so each unittest method becomes one."""
    for cls in classes:
        for name in unittest.TestLoader().getTestCaseNames(cls):
            def run(cls=cls, name=name):
                result = cls(name).run()
                bad = result.errors + result.failures
                assert not bad, "\n".join(text for _, text in bad)
            run.__name__ = f"test_{cls.__name__}_{name}"
            globals()[run.__name__] = run
    for cls in classes:
        del globals()[cls.__name__]   # pytest would collect the TestCase too, and run it twice


_as_functions(AlignmentTests, RestorationSupportTests)
