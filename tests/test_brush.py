import tempfile
from pathlib import Path
import unittest
from PIL import Image
from src.brush import prepare_brush_dataset, ply_count
from src.model import read_model, write_model
from src.sfm import known_shared_intrinsics


class BrushAdapterTests(unittest.TestCase):
    def test_known_intrinsics_scale_without_reading_poses(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)
            (path/'cameras.txt').write_text('0 OPENCV 1000 800 600 610 500 400 .1 .2 .3 .4\n')
            manifest = {'model_path':d,'images':[{'size':[500,400],'original_size':[1000,800]}]}
            options,source = known_shared_intrinsics(manifest)
            self.assertEqual(options['ImageReader.camera_model'],'OPENCV')
            self.assertEqual(list(map(float,options['ImageReader.camera_params'].split(','))),[300,305,250,200,.1,.2,.3,.4])
            self.assertEqual(source,str(path/'cameras.txt'))

    def test_roundtrip_split_and_duplicate_stems(self):
        # Small synthetic unit fixture, never a claimed reconstruction result.
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            cameras = [{'id':1,'model':'PINHOLE','width':64,'height':48,'params':[50.,50.,32.,24.]}]
            images = []
            for idx,name in enumerate(['a/same.png','b/same.png','c/same.png','d/same.png'],1):
                path = root/'source'/name
                path.parent.mkdir(parents=True,exist_ok=True)
                Image.new('RGB',(64,48),(60,80,100)).save(path)
                images.append({'id':idx,'name':name,'camera_id':1,'qvec':[1.,0.,0.,0.],
                    'tvec':[0.,0.,0.],'observations':[[32.,24.,1],[37.,24.,2]]})
            points = [{'id':1,'xyz':[0.,0.,10.],'rgb':[100,100,100],'error':0.,'track':[[i,0] for i in range(1,5)]},
                      {'id':2,'xyz':[1.,0.,10.],'rgb':[100,100,100],'error':0.,'track':[[1,1],[3,1]]}]
            scene = {'cameras':cameras,'images':images,'points':points,'image_root':str(root/'source')}
            split = prepare_brush_dataset(scene,root/'converted',{'max_resolution':32,'holdout_every':2,
                'max_initial_points':20,'max_splats':100})
            self.assertEqual(len(split['train']),2)
            self.assertEqual(len(split['test']),2)
            self.assertEqual(split['initial_points'],1)
            model = read_model(root/'converted/sparse/0')
            self.assertEqual(model['points'][0]['track'],points[0]['track'])
            self.assertEqual(model['cameras'][0]['params'],[25.,25.,16.,12.])
            self.assertEqual(len({i['name'] for i in model['images']}),4)
            self.assertTrue(all(i['observations'][1][2]==-1 for i in model['images']))
            self.assertEqual(images[0]['name'],'a/same.png')

    def test_invalid_export_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'invalid.ply'
            path.write_bytes(b'ply\nformat ascii 1.0\nelement vertex 0\nend_header\n')
            with self.assertRaises(ValueError):
                ply_count(path)


if __name__=='__main__':
    unittest.main()
