# -*- coding: utf-8 -*-
"""Offline regression tests for Transfer V2 using synthetic fixtures."""
from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import pytest

cv2 = pytest.importorskip("cv2")
import numpy as np
from PIL import Image

from autoedit.transfer import ai_transfer_v2 as transfer


def patterned(width=192, height=144, dark=False):
    yy, xx = np.mgrid[:height, :width]
    if dark:
        value = 20 + 4*np.sin(xx*.7) + 3*np.cos(yy*.4) + (xx > width/2)*18
        rgb = np.repeat(value[..., None], 3, axis=2)
    else:
        value = 80 + 10*np.sin(xx*.8) + 5*np.cos(yy*.4) + (xx > width/2)*40
        rgb = np.stack((value+3*np.sin(yy*.2), value, value-4*np.cos(xx*.1)), axis=2)
    return np.clip(rgb+.5, 0, 255).astype(np.uint8)


def exposed(rgb, stops):
    srgb=rgb.astype(np.float32)/255.
    linear=np.where(srgb<=.04045,srgb/12.92,((srgb+.055)/1.055)**2.4)*2.**stops
    result=np.where(linear<=.0031308,linear*12.92,1.055*linear**(1/2.4)-.055)
    return np.clip(result*255+.5,0,255).astype(np.uint8)


def fitted(source, reference=None, **kwargs):
    one=np.ones(source.shape[:2],np.float32)
    return transfer.fit_tone(source,source if reference is None else reference,one,one,**kwargs)


def render(source, tone, details=None, strength=1.):
    h,w=source.shape[:2]
    return transfer.render_tile(source,tone,details,0,0,w,h,strength=strength)


def reconstruction_scene():
    y,x=np.mgrid[:192,:256].astype(np.float32)
    broad=115+25*np.sin(x/11)+20*np.cos(y/14)+15*np.sin((x+y)/19)
    fine=12*np.sin(x*1.5)*np.cos(y*1.2)
    target=np.stack((broad+fine,broad-fine*.4,broad+fine*.7),axis=2)
    reference=np.clip(target,0,255).astype(np.uint8)
    source=cv2.GaussianBlur(reference,(0,0),1.4)
    one=np.ones(source.shape[:2],np.float32)
    pair={'source':source,'global_aligned':reference,'global_valid':one,
          'audit':{'matrix_work':np.eye(3).tolist(),'reference_work_size':[256,192]}}
    polygon=[[.5,.25],[1,.25],[1,1],[.35,1],[.35,.7]]
    return source,reference,pair,polygon


class RegionalReconstructionContracts(unittest.TestCase):
    def test_coherent_generated_rgb_is_retained_and_outside_is_exact_source(self):
        source,reference,pair,polygon=reconstruction_scene()
        model,audit=transfer.fit_reconstruction(pair,polygon)
        output=transfer.render_tile(source,None,None,0,0,256,192,reconstruction=model)
        alpha=transfer._polygon_mask((192,256),polygon)
        self.assertGreater(int((alpha==1).sum()),15000)
        np.testing.assert_array_equal(output[alpha==1],reference[alpha==1])
        np.testing.assert_array_equal(output[alpha==0],source[alpha==0])
        # Actual image boundaries are not feathered back to the blurry source.
        np.testing.assert_array_equal(output[-1,160:],reference[-1,160:])
        self.assertFalse(audit['historical_truth_claimed'])
        self.assertFalse(audit['local_flow_used'])

    def test_native_source_noise_cannot_obscure_admitted_reconstruction_and_tiles_match(self):
        source,reference,pair,polygon=reconstruction_scene()
        model,_=transfer.fit_reconstruction(pair,polygon)
        native=cv2.resize(source,(512,384),interpolation=cv2.INTER_LINEAR).astype(np.int16)
        yy,xx=np.mgrid[:384,:512]
        native=np.clip(native+(((xx+yy)%2)*2-1)[...,None]*6,0,255).astype(np.uint8)
        expected=transfer.render_tile(native,None,None,0,0,512,384,reconstruction=model)
        result=np.empty_like(native)
        for y in range(0,384,64):
            for x in range(0,512,64):
                result[y:y+64,x:x+64]=transfer.render_tile(native[y:y+64,x:x+64],None,None,x,y,512,384,reconstruction=model)
        np.testing.assert_array_equal(result,expected)
        target=transfer.grade._sample(reference,0,0,512,384,512,384)
        alpha=transfer._polygon_mask((384,512),polygon)
        np.testing.assert_array_equal(result[alpha==1],target[alpha==1])
        np.testing.assert_array_equal(result[alpha==0],native[alpha==0])

    def test_incorrect_broad_geometry_global_motion_or_missing_overlap_rejected(self):
        source,reference,pair,polygon=reconstruction_scene()
        for kind in ('wrong_shape','global_motion','missing_overlap'):
            with self.subTest(kind=kind):
                changed=dict(pair)
                if kind=='wrong_shape':
                    changed['global_aligned']=np.roll(reference,32,axis=1)
                elif kind=='global_motion':
                    changed['audit']=dict(pair['audit'],matrix_work=[[1,0,18],[0,1,0],[0,0,1]])
                else:
                    valid=pair['global_valid'].copy();valid[80:140,120:200]=0
                    changed['global_valid']=valid
                with self.assertRaises(transfer.grade.ReferenceMismatch):
                    transfer.fit_reconstruction(changed,polygon)

    def test_invalid_polygon_and_combined_intents_rejected(self):
        for polygon in ([[0,0],[1,1],[0,1],[1,0]], [[0,0],[1,0],[1,float('nan')]],
                        [[0,0],[1,0],[1,1],[0,0]], [[0,0],[1,0]], 'invalid',
                        [[0,0],[1,0],[1,1],[.5,0],[0,1]]):
            with self.subTest(polygon=polygon):
                with self.assertRaises(ValueError):transfer._reconstruction_polygon(polygon)
        polygon=[[.4,.4],[1,.4],[1,1],[.4,1]]
        for options in ({'generated_details':False},{'mode':'restore'},{'redness':.5},
                        {'architectural_details':True},{'protected_regions':[[.5,.5,.7,.7]]}):
            with self.assertRaisesRegex(ValueError,'Regional reconstruction requires'):
                transfer.transfer('unread-source','unread-reference','unused.png',reconstruction_polygon=polygon,**options)

    def test_reference_invalid_border_never_blends_black_into_output(self):
        source,reference,pair,polygon=reconstruction_scene()
        model,_=transfer.fit_reconstruction(pair,polygon)
        model['reference_rgb']=reference.copy();model['reference_rgb'][:,-1]=0
        model['valid']=model['valid'].copy();model['valid'][:,-1]=0
        result=transfer.render_tile(source,None,None,0,0,256,192,reconstruction=model)
        np.testing.assert_array_equal(result[:,-1],source[:,-1])

    def test_native_reference_sampler_retains_detail_absent_from_work_grid(self):
        source,reference,pair,polygon=reconstruction_scene()
        model,_=transfer.fit_reconstruction(pair,polygon)
        yy,xx=np.mgrid[:384,:512]
        native=np.clip(cv2.resize(reference,(512,384)).astype(np.int16)+
                       (((xx+yy)%2)*2-1)[...,None]*5,0,255).astype(np.uint8)
        model.update(native_reference_rgb=native,native_source_size=(512,384),
                     native_source_to_reference=np.eye(3))
        original=cv2.resize(source,(512,384))
        result=transfer.render_tile(original,None,None,0,0,512,384,reconstruction=model)
        alpha=transfer._polygon_mask((384,512),polygon)
        np.testing.assert_array_equal(result[alpha==1],native[alpha==1])
        tiled=np.empty_like(result)
        for y in range(0,384,64):
            for x in range(0,512,64):
                tiled[y:y+64,x:x+64]=transfer.render_tile(original[y:y+64,x:x+64],None,None,x,y,512,384,reconstruction=model)
        np.testing.assert_array_equal(tiled,result)
        model['native_source_to_reference']=np.array([[1.,0,4.],[0,1.,0],[0,0,1.]])
        invalid=transfer.render_tile(original,None,None,0,0,512,384,reconstruction=model)
        np.testing.assert_array_equal(invalid[:,-4:],original[:,-4:])


class ToneContracts(unittest.TestCase):
    def test_explicit_region_preserves_crane_contrast_and_blocks_generated_detail(self):
        h, w = 200, 240
        source = np.full((h, w, 3), 24, np.uint8)
        reference = np.full_like(source, 30)
        crane = np.zeros((h, w), np.uint8)
        cv2.line(crane, (108, 165), (128, 35), 255, 2)
        cv2.line(crane, (118, 165), (137, 35), 255, 2)
        for y in range(45, 160, 14):
            x = round(108+(165-y)*20/130)
            cv2.line(crane, (x, y), (x+10, y-6), 255, 1)
        source[crane > 0] = 72
        reference[crane > 0] = 50  # Present, but flattened; absence detection is insufficient.
        boxes = [[.38, .12, .62, .88]]
        tone = fitted(source, reference, protected_regions=boxes)
        expected = render(source, tone)
        details = {'native_detail_keep': np.zeros((h, w), np.float32),
                   'residual_luminance': np.full((h, w), 15, np.float32),
                   'base_luminance_work': transfer.grade._lab(expected)[..., 0]}
        result = render(source, tone, details)
        # Actual image geometry defines the object and its nearby background;
        # the assertion does not rely on the implementation's protection scores.
        ring = (cv2.dilate(crane, np.ones((13, 13), np.uint8)) > 0) & (cv2.dilate(crane, np.ones((7, 7), np.uint8)) == 0)
        source_l, result_l = (transfer.grade._lab(a)[..., 0] for a in (source, result))
        contrast = lambda a: float(a[crane > 0].mean()-a[ring].mean())
        self.assertGreater(contrast(result_l), .97*contrast(source_l))
        self.assertLess(contrast(result_l), 1.03*contrast(source_l))
        np.testing.assert_array_equal(result[30:170, 94:145], expected[30:170, 94:145])
        # Chroma/tone handling is not an RGB source rectangle; the sky receives
        # the same light offset as its surrounding reference background.
        self.assertGreater(float(result_l[50:150, 95:100].mean()), float(source_l[50:150, 95:100].mean())+1)

    def test_explicit_region_identity_full_frame_and_finite_boundaries(self):
        source = patterned()
        for boxes in ([[.35, .2, .65, .8]], [[0, 0, 1, 1]], [[0, .1, .3, .9], [.2, 0, .5, 1]]):
            tone = fitted(source, protected_regions=boxes)
            self.assertTrue(np.isfinite(tone['explicit_protected_light_delta']).all())
            result = render(source, tone)
            self.assertLessEqual(int(np.abs(result.astype(np.int16)-source).max()), 1)

    def test_explicit_region_leaves_far_outside_unchanged_and_feathers_without_step(self):
        source = patterned(600, 400)
        target = exposed(source, -.7)
        boxes = [[.35, .25, .65, .75]]
        normal = fitted(source, target)
        protected = fitted(source, target, protected_regions=boxes)
        before = transfer.tone_lab(source, normal, 0, 0, 600, 400)
        after = transfer.tone_lab(source, protected, 0, 0, 600, 400)
        np.testing.assert_array_equal(after[:, :180], before[:, :180])
        np.testing.assert_array_equal(after[:, 420:], before[:, 420:])
        np.testing.assert_array_equal(after[..., 1:], before[..., 1:])
        mask = transfer._region_mask((400, 600), boxes)
        self.assertTrue(np.isfinite(after).all())
        self.assertLess(float(np.max(np.abs(np.diff(mask[200])))), .19)
        np.testing.assert_array_equal(mask[100:300, 210:390], 1.)

    def test_explicit_protection_native_tiling_matches_full_frame(self):
        source = patterned(387, 291)
        work = cv2.resize(source, (129, 97), interpolation=cv2.INTER_AREA)
        tone = fitted(work, exposed(work, -.5), protected_regions=[[.32, .07, .38, .25]])
        details = {'native_detail_keep': np.full((97, 129), .2, np.float32),
                   'residual_luminance': np.full((97, 129), 4., np.float32),
                   'base_luminance_work': transfer.grade._lab(render(work, tone))[..., 0]}
        expected = render(source, tone, details)
        result = np.empty_like(source)
        for y in range(0, 291, 64):
            for x in range(0, 387, 64):
                result[y:y+64, x:x+64] = transfer.render_tile(source[y:y+64, x:x+64], tone, details, x, y, 387, 291)
        np.testing.assert_array_equal(result, expected)

    def test_identity_preserves_low_contrast_texture(self):
        source=patterned()
        for mode in ('retouch','restore'):
            with self.subTest(mode=mode):
                result=render(source,fitted(source,mode=mode))
                error=np.abs(result.astype(float)-source)
                self.assertLessEqual(float(error.max()),1.,'An identity reference must not flatten local texture')
                self.assertLess(float(error.mean()),.35)

    def test_constant_exposure_retains_dark_texture_and_edge_shape(self):
        source=patterned(dark=True)
        target=exposed(source,2.)
        result=render(source,fitted(source,target,mode='retouch'))
        expected=transfer.grade._lab(target)[...,0]
        observed=transfer.grade._lab(result)[...,0]
        error=np.abs(result.astype(float)-target)
        self.assertLessEqual(float(np.percentile(error,99)),2.)
        # A known exposure transform scales dark facial texture rather than
        # adding a flat gray offset. Test both sides of a real source edge.
        for region in ((slice(20,120),slice(20,75)),(slice(20,120),slice(115,170))):
            ratio=np.std(observed[region])/np.std(expected[region])
            self.assertGreater(float(ratio),.95)
            self.assertLess(float(ratio),1.05)
        strip=(slice(10,-10),slice(source.shape[1]//2-10,source.shape[1]//2+11))
        self.assertLess(float(np.abs(observed[strip]-expected[strip]).max()),1.,
                        'Exposure fit must not create an edge halo')

    def test_invalid_reference_border_does_not_bias_identity(self):
        source=patterned()
        one=np.ones(source.shape[:2],np.float32);valid=one.copy();valid[:,:20]=0
        target=source.copy();target[:,:20]=[255,0,255]
        tone=transfer.fit_tone(source,target,valid,one,mode='restore')
        result=render(source,tone)
        self.assertLessEqual(float(np.abs(result.astype(float)-source).max()),1.)

    def test_tone_preserves_source_only_crane_while_background_darkens(self):
        # The reference deletes a thin coherent object while making its sky
        # darker. It may guide the sky tone, but must not erase the object.
        h,w=192,256
        yy,xx=np.mgrid[:h,:w]
        background=25+1.2*np.sin(xx/43)+.8*np.cos(yy/31)
        source=np.repeat(np.round(background)[...,None],3,axis=2).astype(np.uint8)
        reference=exposed(source,-.8)
        crane=np.zeros((h,w),np.uint8)
        cv2.line(crane,(112,170),(142,18),255,2)
        cv2.line(crane,(125,170),(149,18),255,2)
        for y in range(35,165,14):
            left=round(112+(170-y)*30/152)
            right=round(125+(170-y)*24/152)
            cv2.line(crane,(left,y),(right,y-5),255,1)
        source[crane>0]=[64,64,64]
        result=render(source,fitted(source,reference,mode='retouch'))
        source_l=transfer.grade._lab(source)[...,0]
        reference_l=transfer.grade._lab(reference)[...,0]
        result_l=transfer.grade._lab(result)[...,0]
        # A nearby sky annulus gives local object/background contrast; this
        # is independent of the implementation's protection mask or scores.
        ring=((cv2.dilate(crane,np.ones((17,17),np.uint8))>0)
              & (cv2.dilate(crane,np.ones((9,9),np.uint8))==0))
        contrast=lambda luminance: float(luminance[crane>0].mean()-luminance[ring].mean())
        self.assertGreaterEqual(contrast(result_l),.9*contrast(source_l),
                                'Source-only object must retain at least 90% local L contrast')
        self.assertLess(float(np.abs(result_l[:,:70]-reference_l[:,:70]).mean()),.25,
                        'Preserving the object must still transfer the background tone')
        self.assertLess(float(np.abs(result_l[ring]-reference_l[ring]).mean()),1.,
                        'Protection must not leave a bright ring in the adjacent sky')

    def test_redness_changes_only_a_in_selected_materials(self):
        source=patterned();h,w=source.shape[:2]
        target_lab=transfer.grade._lab(source);target_lab[...,1]+=8
        target=np.clip(transfer.grade._rgb(target_lab)*255+.5,0,255).astype(np.uint8)
        skin=np.zeros((h,w),np.float32);skin[25:115,35:85]=1
        clothes=np.zeros((h,w),np.float32);clothes[25:115,110:160]=1
        masks={'skin':skin,'clothing':clothes}
        normal=fitted(source,target,masks=masks,redness=0.)
        corrected=fitted(source,target,masks=masks,redness=.8)
        baseline=transfer.tone_lab(source,normal,0,0,w,h)
        output=transfer.tone_lab(source,corrected,0,0,w,h)
        np.testing.assert_array_equal(output[...,0],baseline[...,0])
        np.testing.assert_array_equal(output[...,2],baseline[...,2])
        np.testing.assert_array_equal(output[:10],baseline[:10])
        self.assertLess(float((output-baseline)[40:100,45:75,1].mean()),-4.)
        self.assertLess(float((output-baseline)[40:100,120:150,1].mean()),-4.)

    def test_redness_does_not_reverse_a_reference_red_reduction(self):
        source=patterned();target_lab=transfer.grade._lab(source);target_lab[...,1]-=4
        target=np.clip(transfer.grade._rgb(target_lab)*255+.5,0,255).astype(np.uint8)
        masks={'skin':np.ones(source.shape[:2],np.float32)}
        model=fitted(source,target,masks=masks,redness=1.)
        self.assertLess(float(np.abs(model['red_delta']).max()),.1)

    def test_monochrome_lock_neutralizes_chroma_without_changing_tone(self):
        source=patterned();target=exposed(source,.6)
        ordinary=fitted(source,target,monochrome=False)
        neutral=fitted(source,target,monochrome=True)
        h,w=source.shape[:2]
        before=transfer.tone_lab(source,ordinary,0,0,w,h)
        after=transfer.tone_lab(source,neutral,0,0,w,h)
        np.testing.assert_array_equal(before[...,0],after[...,0])
        np.testing.assert_array_equal(after[...,1:],0)
        result=render(source,neutral)
        self.assertLessEqual(int(np.ptp(result.astype(np.int16),axis=2).max()),1)

    def test_strength_zero_is_exact_rgb_without_model_access(self):
        source=np.random.default_rng(11).integers(0,256,(83,107,3),dtype=np.uint8)
        result=transfer.render_tile(source,None,None,7,13,300,200,strength=0.)
        np.testing.assert_array_equal(source,result)
        self.assertFalse(np.shares_memory(source,result))

    def test_native_tiling_matches_full_render_with_detail_attenuation(self):
        source=patterned(387,291)
        work=cv2.resize(source,(129,97),interpolation=cv2.INTER_AREA)
        tone=fitted(work,exposed(work,.7),mode='restore')
        yy,xx=np.mgrid[:97,:129].astype(np.float32)
        details={'native_detail_keep':(.45+.25*np.sin(xx/30)**2).astype(np.float32),
                 'residual_luminance':(.8*np.sin(xx/17)*np.cos(yy/11)).astype(np.float32),
                 'base_luminance_work':transfer.grade._lab(render(work,tone))[...,0],
                 'native_detail_sigma_work':.65,'work_shape':(97,129)}
        expected=render(source,tone,details)
        h,w=source.shape[:2]
        # The current compositor is pointwise on sampled fields: production
        # has no native convolution and intentionally needs no tile halo.
        halo=0
        for tile in (64,128):
            with self.subTest(tile=tile):
                result=np.empty_like(source)
                for y in range(0,h,tile):
                    for x in range(0,w,tile):
                        x0,y0=max(0,x-halo),max(0,y-halo)
                        x1,y1=min(w,x+tile+halo),min(h,y+tile+halo)
                        value=transfer.render_tile(source[y0:y1,x0:x1],tone,details,x0,y0,w,h)
                        tw,th=min(tile,w-x),min(tile,h-y)
                        result[y:y+th,x:x+tw]=value[y-y0:y-y0+th,x-x0:x-x0+tw]
                self.assertLessEqual(int(np.abs(result.astype(np.int16)-expected).max()),1,
                                     'Padded tiles must not leave seams')


class PathContracts(unittest.TestCase):
    def setUp(self):
        self.temporary=tempfile.TemporaryDirectory(prefix='ai-transfer-v2-selftest-')
        self.directory=Path(self.temporary.name)
        self.source=self.directory/'source.png';self.reference=self.directory/'reference.png'
        Image.fromarray(patterned(96,72)).save(self.source)
        Image.fromarray(exposed(patterned(96,72),.5)).save(self.reference)
        self.original_bytes=self.source.read_bytes()

    def tearDown(self):
        self.assertEqual(self.source.read_bytes(),self.original_bytes)
        self.temporary.cleanup()

    def reject_before_registration(self,exception,**kwargs):
        args={'original':self.source,'reference':self.reference,'out':self.directory/'out.png'}
        args.update(kwargs)
        with mock.patch.object(transfer.registration,'prepare_pair',side_effect=AssertionError('Registration must not run')) as registration:
            with self.assertRaises(exception):transfer.transfer(**args)
            registration.assert_not_called()

    def test_existing_output_is_preserved_before_render(self):
        output=self.directory/'out.png';output.write_bytes(b'earlier-result')
        self.reject_before_registration(FileExistsError)
        self.assertEqual(output.read_bytes(),b'earlier-result')

    def test_invalid_protected_regions_rejected_before_registration(self):
        for regions in ([[-.1, 0, .5, 1]], [[.7, 0, .5, 1]], [[0, 0, 1, float('nan')]],
                        [[0, 0, 1]], '0 0 1 1', [[False, 0, 1, 1]], [['0', 0, 1, 1]]):
            with self.subTest(regions=regions):
                self.reject_before_registration(ValueError, protected_regions=regions)

    def test_direct_input_alias_rejected(self):
        self.reject_before_registration(ValueError,out=self.source)

    def test_hardlink_input_alias_rejected(self):
        alias=self.directory/'alias.png';os.link(self.source,alias)
        self.reject_before_registration(ValueError,out=alias)
        self.assertEqual(alias.read_bytes(),self.original_bytes)

    def test_symlink_input_alias_rejected(self):
        alias=self.directory/'alias.png';alias.symlink_to(self.source)
        self.reject_before_registration(ValueError,preview=alias)

    def test_duplicate_output_paths_rejected(self):
        output=self.directory/'out.png'
        self.reject_before_registration(ValueError,preview=output)

    def test_unsupported_image_output_rejected_before_render(self):
        self.reject_before_registration(ValueError,out=self.directory/'out.tiff')

    def test_unsupported_preview_rejected_before_any_publication(self):
        self.reject_before_registration(ValueError,preview=self.directory/'preview.tiff')
        self.assertFalse((self.directory/'out.png').exists())

    def test_late_publication_collision_rolls_back_only_owned_links(self):
        first=self.directory/'first.private';first.write_bytes(b'first-payload')
        second=self.directory/'second.private';second.write_bytes(b'second-payload')
        output=self.directory/'out.png';preview=self.directory/'preview.png'
        preview.write_bytes(b'concurrent-foreign-result')
        with self.assertRaises(FileExistsError):
            transfer._publish([(first,output),(second,preview)])
        self.assertFalse(output.exists(),'Earlier publication must roll back after a later collision')
        self.assertEqual(preview.read_bytes(),b'concurrent-foreign-result')
        self.assertEqual(first.read_bytes(),b'first-payload')
        self.assertEqual(second.read_bytes(),b'second-payload')

    def test_real_identity_transfer_png_pixels_size_and_audit(self):
        # Distinct input files contain an identical generated textured image.
        # All core stages, including SIFT/flow, execute without mocks.
        rng=np.random.default_rng(725)
        noise=rng.normal(0,22,(240,320,3)).astype(np.float32)
        noise=cv2.GaussianBlur(noise,(0,0),.8)
        source=np.clip(patterned(320,240).astype(np.float32)+noise,0,255).astype(np.uint8)
        original=self.directory/'integration-original.png'
        reference=self.directory/'integration-reference.png'
        Image.fromarray(source).save(original);Image.fromarray(source).save(reference)
        output=self.directory/'integration-out.png'
        preview=self.directory/'integration-preview.png'
        audit=self.directory/'integration-audit.json'
        before_original=transfer.sha(original);before_reference=transfer.sha(reference)
        record=transfer.transfer(original,reference,output,preview=preview,audit=audit,
                                 generated_details=True,tile_size=64)
        with Image.open(output) as saved:
            saved.load();self.assertEqual(saved.size,(320,240));self.assertEqual(saved.mode,'RGB')
            self.assertIn('icc_profile',saved.info)
            error=np.abs(np.asarray(saved).astype(np.int16)-source)
            self.assertLessEqual(int(error.max()),1)
        self.assertEqual(json.loads(audit.read_text()),record)
        self.assertEqual(record['status'],'ok')
        self.assertEqual(record['output']['sha256'],transfer.sha(output))
        self.assertEqual(record['inputs']['original']['sha256'],before_original)
        self.assertEqual(record['inputs']['reference']['sha256'],before_reference)
        self.assertEqual(transfer.sha(original),before_original)
        self.assertEqual(transfer.sha(reference),before_reference)
        self.assertEqual(record['tiles'],20)
        self.assertTrue(preview.exists())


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


_as_functions(RegionalReconstructionContracts, ToneContracts, PathContracts)


def test_importing_the_package_does_not_import_cv2():
    import subprocess
    import sys
    root = Path(__file__).resolve().parent.parent
    code = "import sys, autoedit.transfer as t; t.available(); assert 'cv2' not in sys.modules"
    done = subprocess.run([sys.executable, "-c", code], cwd=root, capture_output=True, text=True,
                          env={**os.environ, "PYTHONPATH": str(root / "src")})
    assert done.returncode == 0, done.stderr
