"""Mechanism checks for signed detail transfer, independent of photo preferences."""
import unittest

import pytest

cv2 = pytest.importorskip("cv2")
import numpy as np

from autoedit.transfer import ai_transfer_v2_detail as detail


def scene(n=192):
    y, x = np.mgrid[:n, :n].astype(np.float32)
    gray = 110 + 26*np.sin(x/16.) + 18*np.cos(y/21.)
    gray += 24*np.exp(-((x-n*.4)**2+(y-n*.45)**2)/(n*.09)**2)
    gray += 8*np.sin(x/2.3)*np.cos(y/2.9)
    return np.repeat(np.clip(gray, 0, 255).astype(np.uint8)[..., None], 3, axis=2)


class DetailTests(unittest.TestCase):
    def fit(self, source, reference, mode="retouch", confidence=None, roi=None):
        ones = np.ones(source.shape[:2], np.float32)
        return detail.fit_detail(source, source, reference, ones,
                                 ones if confidence is None else confidence,
                                 mode=mode, roi=roi)

    def test_identity_no_residual_or_native_detail_loss(self):
        source = scene()
        for mode in ("retouch", "restore"):
            model, audit = self.fit(source, source, mode)
            np.testing.assert_array_equal(model["residual_luminance"], 0.)
            np.testing.assert_array_equal(model["native_detail_keep"], 1.)
            self.assertFalse(audit["generated_historical_truth"])

    def test_failed_local_registration_cannot_borrow_or_suppress(self):
        source = scene()
        reference = cv2.GaussianBlur(source, (0, 0), 1.2)
        confidence = np.ones(source.shape[:2], np.float32)
        confidence[55:120, 70:140] = 0
        model, _ = self.fit(source, reference, "restore", confidence)
        np.testing.assert_array_equal(model["residual_luminance"][55:120, 70:140], 0.)
        np.testing.assert_array_equal(model["native_detail_keep"][55:120, 70:140], 1.)
        self.assertGreater(float(np.abs(model["residual_luminance"]).mean()), .05)

    def test_identity_with_invalid_black_reference_border_and_hole_is_exact(self):
        source = scene()
        valid = np.ones(source.shape[:2], np.float32)
        valid[:11] = 0
        valid[-7:] = 0
        valid[:, :9] = 0
        valid[:, -13:] = 0
        valid[65:90, 81:111] = 0
        reference = source.copy()
        reference[valid == 0] = 0
        for mode in ("retouch", "restore"):
            with self.subTest(mode=mode):
                model, _ = detail.fit_detail(source, source, reference, valid,
                                             np.ones_like(valid), mode=mode)
                np.testing.assert_array_equal(model["residual_luminance"], 0.)
                np.testing.assert_array_equal(model["native_detail_keep"], 1.)

    def test_invalid_reference_colour_never_changes_valid_detail(self):
        source = scene()
        reference = cv2.GaussianBlur(source, (0, 0), 1.2)
        valid = np.ones(source.shape[:2], np.float32)
        valid[:20] = 0
        valid[:, -25:] = 0
        black, white = reference.copy(), reference.copy()
        black[valid == 0] = 0
        white[valid == 0] = 255
        for mode in ("retouch", "restore"):
            a, _ = detail.fit_detail(source, source, black, valid, valid, mode=mode)
            b, _ = detail.fit_detail(source, source, white, valid, valid, mode=mode)
            np.testing.assert_array_equal(a["residual_luminance"], b["residual_luminance"])
            np.testing.assert_array_equal(a["native_detail_keep"], b["native_detail_keep"])

    def test_no_broad_light_transfer_from_constant_reference(self):
        source = np.full((96, 128, 3), 80, np.uint8)
        reference = np.full_like(source, 180)
        model, _ = self.fit(source, reference, "restore")
        self.assertLess(float(np.abs(model["residual_luminance"]).max()), 1e-4)

    def test_sharper_reference_improves_existing_structure(self):
        reference = scene()
        source = cv2.GaussianBlur(reference, (0, 0), 1.3)
        model, _ = self.fit(source, reference)
        a, b = detail._luminance(source), detail._luminance(reference)
        before = float(np.mean(np.abs(a-b)))
        after = float(np.mean(np.abs(a+model["residual_luminance"]-b)))
        self.assertLess(after, before*.8)
        np.testing.assert_array_equal(model["native_detail_keep"], 1.)

    def test_absent_thin_source_structure_is_protected_in_retouch(self):
        reference = np.full((192, 192, 3), 65, np.uint8)
        source = reference.copy()
        cv2.line(source, (65, 160), (100, 20), (180, 180, 180), 2)
        cv2.line(source, (89, 65), (145, 84), (180, 180, 180), 2)
        model, audit = self.fit(source, reference)
        thin = source[..., 0] > 100
        self.assertGreater(audit["source_only_structure_protected_fraction"], .01)
        np.testing.assert_array_equal(model["residual_luminance"][thin], 0.)

    def test_nearby_cleaned_reference_edge_is_not_a_missing_source_object(self):
        source = np.full((192, 192, 3), 65, np.uint8)
        reference = source.copy()
        cv2.line(source, (80, 20), (80, 172), (180, 180, 180), 3)
        cv2.line(reference, (82, 20), (82, 172), (180, 180, 180), 1)
        protection, _ = detail._source_only_structures(detail._luminance(source),
                                                       detail._luminance(reference))
        self.assertLess(float(protection[30:160, 78:83].max()), .05)
        # A nearby reference edge only prevents falsely declaring an object
        # absent. It does NOT bypass failed registration to permit detail copy.
        confidence = np.zeros(source.shape[:2], np.float32)
        model, _ = self.fit(source, reference, confidence=confidence)
        np.testing.assert_array_equal(model["residual_luminance"], 0.)

    def test_architectural_reconstruction_improves_aligned_structure_only_in_building(self):
        reference = scene()
        source = cv2.GaussianBlur(reference, (0, 0), 1.3)
        one = np.ones(source.shape[:2], np.float32)
        confidence = one*.65
        building = np.zeros_like(one)
        building[24:168, 24:168] = 1
        normal, _ = detail.fit_detail(source, source, reference, one, confidence,
                                      {"building": building})
        rebuilt, audit = detail.fit_detail(source, source, reference, one, confidence,
                                           {"building": building}, architectural_details=True)
        np.testing.assert_array_equal(rebuilt["residual_luminance"][building == 0],
                                      normal["residual_luminance"][building == 0])
        self.assertGreater(audit["architectural_reconstruction_fraction"], .35)
        a, b = detail._luminance(source), detail._luminance(reference)
        region = np.s_[32:160, 32:160]
        normal_error = np.mean(np.abs((a+normal["residual_luminance"]-b)[region]))
        rebuilt_error = np.mean(np.abs((a+rebuilt["residual_luminance"]-b)[region]))
        self.assertLess(float(rebuilt_error), float(normal_error)*.5)

    def test_architectural_reconstruction_does_not_override_geometry_or_person_guards(self):
        source = scene()
        one = np.ones(source.shape[:2], np.float32)
        for confidence, reference, masks in (
            (one*0, cv2.GaussianBlur(source, (0, 0), 1.), {"building": one}),
            (one, 255-source, {"building": one}),
            (one, cv2.GaussianBlur(source, (0, 0), 1.), {"building": one, "person": one}),
        ):
            normal, _ = detail.fit_detail(source, source, reference, one, confidence, masks)
            rebuilt, _ = detail.fit_detail(source, source, reference, one, confidence, masks,
                                           architectural_details=True)
            np.testing.assert_array_equal(rebuilt["architectural_reconstruction"], 0.)
            np.testing.assert_array_equal(rebuilt["residual_luminance"], normal["residual_luminance"])
            np.testing.assert_array_equal(rebuilt["native_detail_keep"], 1.)

    def test_architectural_reconstruction_preserves_missing_source_crane(self):
        reference = np.full((192, 192, 3), 65, np.uint8)
        source = reference.copy()
        cv2.line(source, (65, 160), (100, 20), (180, 180, 180), 2)
        one = np.ones(source.shape[:2], np.float32)
        model, _ = detail.fit_detail(source, source, reference, one, one,
                                     {"building": one}, architectural_details=True)
        thin = source[..., 0] > 100
        np.testing.assert_array_equal(model["residual_luminance"][thin], 0.)
        np.testing.assert_array_equal(model["architectural_reconstruction"][thin], 0.)
        np.testing.assert_array_equal(model["native_detail_keep"][thin], 1.)
        with self.assertRaises(ValueError):
            detail.fit_detail(source, source, reference, one, one,
                              mode="restore", architectural_details=True)

    def test_architectural_full_reference_spectrum_and_native_conflict_replacement(self):
        # Fine panes on a slowly varying facade: blur preserves its arrangement
        # but loses both peak values and within-pane structure.
        y, x = np.mgrid[:192, :192].astype(np.float32)
        gray = 125+22*np.sin(x/23)+18*np.cos(y/27)+47*np.sin(x/1.1)*np.cos(y/1.5)
        reference = np.repeat(np.clip(gray, 0, 255).astype(np.uint8)[..., None], 3, axis=2)
        source = cv2.GaussianBlur(reference, (0, 0), 1.5)
        one = np.ones(source.shape[:2], np.float32)
        building = np.zeros_like(one)
        building[20:172, 20:172] = 1
        normal, _ = detail.fit_detail(source, source, reference, one, one, {"building": building})
        model, audit = detail.fit_detail(source, source, reference, one, one,
                                         {"building": building}, architectural_details=True)
        base, target = detail._luminance(source), detail._luminance(reference)
        core = (model["architectural_reconstruction"] == 1) & (model["native_detail_keep"] == 0)
        self.assertGreater(int(core.sum()), 5000)
        composed = base+model["residual_luminance"]
        # Complete L spectrum, including peaks; no tanh loss or broad source lobe.
        np.testing.assert_allclose(composed[core], target[core], atol=1e-5)
        regular = base+normal["residual_luminance"]
        self.assertTrue(np.all(composed >= np.minimum(regular, target)-1e-5))
        self.assertTrue(np.all(composed <= np.maximum(regular, target)+1e-5))
        # Sub-grid native contamination cannot leak back into a fully supported
        # replacement. The same work-grid base is subtracted exactly once.
        size = (384, 384)
        up = lambda a: cv2.resize(a, size, interpolation=cv2.INTER_LINEAR)
        sampled_base, sampled_target = up(base), up(target)
        yy, xx = np.mgrid[:384, :384]
        native = sampled_base+((xx+yy) % 2*2-1).astype(np.float32)*4
        sampled_keep = up(model["native_detail_keep"])
        result = detail.compose_luminance(native, sampled_base, up(model["residual_luminance"]), sampled_keep)
        native_core = (up(model["architectural_reconstruction"]) == 1) & (sampled_keep == 0)
        np.testing.assert_allclose(result[native_core], sampled_target[native_core], atol=2e-5)
        self.assertTrue(audit["architectural_admission"]["native_extra_detail_attenuated"])

    def test_architectural_identity_keeps_native_detail_with_invalid_reference_holes(self):
        source = scene()
        valid = np.ones(source.shape[:2], np.float32)
        valid[:, :15] = 0
        valid[60:90, 80:110] = 0
        reference = source.copy()
        reference[valid == 0] = 0
        model, _ = detail.fit_detail(source, source, reference, valid, valid,
                                     {"building": np.ones_like(valid)}, architectural_details=True)
        np.testing.assert_array_equal(model["residual_luminance"], 0.)
        np.testing.assert_array_equal(model["native_detail_keep"], 1.)

    def test_architectural_roi_and_failed_local_hole_are_exactly_excluded(self):
        reference = scene()
        source = cv2.GaussianBlur(reference, (0, 0), 1.5)
        one = np.ones(source.shape[:2], np.float32)
        confidence = one.copy()
        confidence[90:110, 90:110] = 0
        roi = np.zeros_like(one)
        roi[40:150, 40:150] = 1
        model, _ = detail.fit_detail(source, source, reference, one, confidence,
                                     {"building": one}, roi=roi, architectural_details=True)
        excluded = (roi == 0) | (confidence == 0)
        np.testing.assert_array_equal(model["residual_luminance"][excluded], 0.)
        np.testing.assert_array_equal(model["native_detail_keep"][excluded], 1.)

    def test_restore_replaces_excess_texture_without_restoring_truth_claim(self):
        reference = scene()
        rng = np.random.default_rng(73)
        noisy = reference.astype(np.float32)+rng.normal(0, 12, reference.shape[:2])[..., None]
        source = np.clip(noisy, 0, 255).astype(np.uint8)
        model, audit = self.fit(source, reference, "restore")
        a, b = detail._luminance(source), detail._luminance(reference)
        self.assertLess(float(np.mean(np.abs(a+model["residual_luminance"]-b))),
                        float(np.mean(np.abs(a-b)))*.65)
        self.assertLess(float(model["native_detail_keep"].mean()), .8)
        self.assertFalse(audit["generated_historical_truth"])
        self.assertEqual(audit["bands"][-1]["sigma_work"], 22.4)

    def test_restore_does_not_attenuate_clean_source_because_mode_alone(self):
        source = cv2.GaussianBlur(scene(), (0, 0), 1.0)
        reference = scene()
        model, _ = self.fit(source, reference, "restore")
        self.assertGreater(float(model["native_detail_keep"].mean()), .99)

    def test_roi_excludes_unrequested_regions(self):
        reference = scene()
        source = cv2.GaussianBlur(reference, (0, 0), 1.3)
        roi = np.zeros(source.shape[:2], np.float32)
        roi[96:, 96:] = 1
        model, _ = self.fit(source, reference, roi=roi)
        np.testing.assert_array_equal(model["residual_luminance"][roi == 0], 0.)
        result, audit = detail.source_roi_sharpen(source, roi)
        np.testing.assert_array_equal(result[roi == 0], source[roi == 0])
        self.assertFalse(audit["deblur_recovery_claimed"])

    def test_wrong_grids_and_nonfinite_confidence_rejected(self):
        source = scene()
        confidence = np.ones(source.shape[:2], np.float32)
        confidence[3, 4] = np.nan
        with self.assertRaises(ValueError):
            self.fit(source, source, confidence=confidence)
        with self.assertRaises(ValueError):
            self.fit(source, source[:100])

    def test_native_excess_removal_does_not_remove_represented_detail_twice(self):
        reference = scene(96)
        source = cv2.GaussianBlur(reference, (0, 0), .9)
        model, _ = self.fit(source, reference, "restore")
        np.testing.assert_array_equal(model["base_luminance_work"], detail._luminance(source))
        work = cv2.resize(model["base_luminance_work"], (288, 288), interpolation=cv2.INTER_LINEAR)
        delta = cv2.resize(model["residual_luminance"], (288, 288), interpolation=cv2.INTER_LINEAR)
        y, x = np.mgrid[:288, :288]
        native_excess = ((x+y) % 2*2-1).astype(np.float32)*2.
        native = work+native_excess
        clean = detail.compose_luminance(native, work, delta, np.zeros_like(work))
        np.testing.assert_allclose(clean, work+delta, atol=1e-5)
        retained = detail.compose_luminance(native, work, delta, np.ones_like(work))
        np.testing.assert_allclose(retained, work+delta+native_excess, atol=1e-5)
        # Even spatially varying attenuation cannot change signal already
        # represented on the work grid when no above-work source detail exists.
        varying_keep = (x/287.).astype(np.float32)
        no_excess = detail.compose_luminance(work, work, delta, varying_keep)
        np.testing.assert_allclose(no_excess, work+delta, atol=1e-5)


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


_as_functions(DetailTests)
