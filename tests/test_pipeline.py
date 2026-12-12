import copy
import tempfile
import unittest
from pathlib import Path
import numpy as np
from src.common import safe_relative, disjoint
from src.model import read_model, resize_model, intrinsic, camera_matrix, rotation
from src.evaluate import reprojection, image_metrics
from src.gaussian import split_views


class GeometryTests(unittest.TestCase):
    def test_world_to_camera_convention(self):
        image = {'qvec':[1,0,0,0],'tvec':[-1,-2,-3]}
        center = -rotation(image['qvec']).T @ image['tvec']
        np.testing.assert_allclose(center,[1,2,3])
        np.testing.assert_allclose(camera_matrix(image) @ [1,2,5,1],[0,0,2,1])

    def test_resize_preserves_projection(self):
        scene = {'cameras':[{'id':7,'model':'SIMPLE_PINHOLE','width':1001,'height':667,'params':[800,500,333]}],
                 'images':[{'id':1,'name':'sub/a.jpg','camera_id':7,'qvec':[1,0,0,0],'tvec':[0,0,0],
                            'observations':[[580,493,9]]}],
                 'points':[{'id':9,'xyz':[1,2,10]}]}
        self.assertAlmostEqual(reprojection(scene)['mean_reprojection_error_working_px'],0)
        scaled = resize_model(copy.deepcopy(scene),{'sub/a.jpg':[500,333]})
        self.assertAlmostEqual(reprojection(scaled)['mean_reprojection_error_working_px'],0)
        self.assertNotEqual(scaled['cameras'][0]['params'][0],scaled['cameras'][0]['params'][1])

    def test_reject_distorted_camera(self):
        with self.assertRaises(ValueError):
            intrinsic({'model':'OPENCV','params':[1]*8})

    def test_holdout_has_no_training_overlap(self):
        views = [{'id':i,'name':f'{i:03}.jpg'} for i in range(14)]
        train,test = split_views(views,5)
        self.assertEqual(len(train),11)
        self.assertEqual(len(test),3)
        self.assertFalse({i['id'] for i in train}&{i['id'] for i in test})

    def test_psnr_identity_and_mismatch(self):
        a = np.zeros((16,16,3),dtype=np.uint8)
        self.assertTrue(image_metrics(a,a)['perfect_match'])
        self.assertAlmostEqual(image_metrics(a,np.full_like(a,255))['psnr_db'],0)

    def test_text_reader_preserves_empty_observations(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root/'cameras.txt').write_text('1 PINHOLE 100 100 50 50 50 50\n')
            (root/'images.txt').write_text('# header\n1 1 0 0 0 0 0 0 1 a.jpg\n\n2 1 0 0 0 0 0 0 1 b.jpg\n50 50 1\n')
            (root/'points3D.txt').write_text('1 0 0 1 255 0 0 0 2 0\n')
            model = read_model(root)
            self.assertEqual(model['images'][0]['observations'],[])
            self.assertEqual(model['images'][1]['observations'],[[50.,50.,1]])


class SafetyTests(unittest.TestCase):
    def test_archive_path_traversal(self):
        for path in ['../bad','C:/bad','/bad','folder/../../bad','folder\\..\\bad','file:stream','CON.txt','bad.']:
            with self.subTest(path=path),self.assertRaises(ValueError):
                safe_relative(path)
        self.assertEqual(safe_relative('folder/image.jpg'),Path('folder/image.jpg'))

    def test_output_must_not_overlap_input(self):
        with self.assertRaises(ValueError):
            disjoint(Path.cwd(),Path.cwd()/'outputs')


if __name__ == '__main__':
    unittest.main()
