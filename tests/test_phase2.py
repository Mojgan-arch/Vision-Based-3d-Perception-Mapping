import unittest
import numpy as np
from src.pose_metrics import similarity,compare_poses
from src.fixed_evaluation import frame


class Phase2Tests(unittest.TestCase):
    def test_similarity_recovers_scale_rotation_translation(self):
        rng=np.random.default_rng(42)
        points=rng.normal(size=(12,3))
        q=np.array([[0.,-1.,0.],[1.,0.,0.],[0.,0.,1.]])
        target=2.7*points@q.T+[4.,5.,6.]
        scale,rot,t=similarity(points,target)
        np.testing.assert_allclose(scale,2.7,atol=1e-12)
        np.testing.assert_allclose(rot,q,atol=1e-12)
        np.testing.assert_allclose(t,[4.,5.,6.],atol=1e-12)

    def test_nerf_camera_basis(self):
        image={'qvec':[1.,0.,0.,0.],'tvec':[-1.,-2.,-3.]}
        camera={'model':'PINHOLE','width':640,'height':426,'params':[400.,410.,320.,213.]}
        result=frame(image,camera,'test.png')
        matrix=np.array(result['transform_matrix'])
        np.testing.assert_allclose(matrix[:3,3],[1.,2.,3.])
        np.testing.assert_allclose(matrix[:3,:3],np.diag([1.,-1.,-1.]))
        self.assertEqual(result['fl_y'],410.)

    def test_pose_identity_error(self):
        images=[{'name':str(i),'qvec':[1.,0.,0.,0.],'tvec':p} for i,p in enumerate([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.],[0.,0.,1.]])]
        report=compare_poses({'images':images},{'images':images})
        self.assertLess(report['center_rmse'],1e-12)
        self.assertLess(report['rotation_mean_degrees'],1e-5)
