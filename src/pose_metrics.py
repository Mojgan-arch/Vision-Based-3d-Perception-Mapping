"""Similarity-aligned camera comparison; reference units are not assumed to be metres."""
import numpy as np
from .model import rotation


def similarity(source,target):
    """Fit target = scale * rotation * source + translation using centered SVD."""
    x,y=np.asarray(source,float),np.asarray(target,float)
    if x.shape!=y.shape or len(x)<3:
        raise ValueError('Need >=3 corresponding camera centers')
    xm,ym=x.mean(0),y.mean(0)
    xc,yc=x-xm,y-ym
    u,s,vt=np.linalg.svd(yc.T@xc/len(x))
    d=np.ones(3)
    d[-1]=np.linalg.det(u@vt)
    q=u@np.diag(d)@vt
    scale=float((s*d).sum()/np.mean(np.sum(xc*xc,axis=1)))
    if not np.isfinite(scale) or scale<=0:
        raise ValueError('Degenerate similarity fit')
    t=ym-scale*q@xm
    return scale,q,t


def compare_poses(estimated,reference):
    """Align common camera centers with Sim(3), then report center and orientation residuals."""
    e={i['name']:i for i in estimated['images']}
    r={i['name']:i for i in reference['images']}
    names=sorted(e.keys()&r.keys())
    def center(i):
        return -rotation(i['qvec']).T@np.array(i['tvec'])
    x=np.array([center(e[n]) for n in names])
    y=np.array([center(r[n]) for n in names])
    scale,q,t=similarity(x,y)
    aligned=scale*x@q.T+t
    errors=np.linalg.norm(aligned-y,axis=1)
    angles=[]
    for n in names:
        delta=rotation(r[n]['qvec'])@q@rotation(e[n]['qvec']).T
        angles.append(float(np.degrees(np.arccos(np.clip((np.trace(delta)-1)/2,-1,1)))))
    extent=float(np.linalg.norm(np.ptp(y,axis=0)))
    return {'matched_cameras':len(names),'alignment':'Least-squares Sim(3) fitted to all common camera centers',
        'translation_units':'Reference coordinate units; metre scale not independently verified',
        'scale':scale,'rotation':q.tolist(),'translation':t.tolist(),
        'center_rmse':float(np.sqrt(np.mean(errors**2))),'center_median':float(np.median(errors)),
        'center_max':float(errors.max()),'reference_camera_extent':extent,
        'center_rmse_percent_extent':float(100*np.sqrt(np.mean(errors**2))/extent),
        'rotation_mean_degrees':float(np.mean(angles)),'rotation_max_degrees':float(max(angles)),
        'per_image':[{'name':n,'center_error':float(err),'rotation_error_degrees':a} for n,err,a in zip(names,errors,angles)]}
