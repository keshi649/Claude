# 第二幅壁画：洞窟透视 → 正对墙面；底色向第一幅靠
import cv2, numpy as np
D="/home/user/Claude/短视频-一颗火星三千年/源码/图/"
a=cv2.imread('out/p5b_mural.png'); H,W=a.shape[:2]; k=W/1700
src=np.float32([[228,122],[1512,118],[1652,676],[84,682]])*k; w,h=2560,1088
M=cv2.getPerspectiveTransform(src,np.float32([[0,0],[w,0],[w,h],[0,h]])); b=cv2.warpPerspective(a,M,(w,h),flags=cv2.INTER_LANCZOS4)
A=cv2.imread(D+'p5_mural.jpg'); la,lb=[cv2.cvtColor(x,cv2.COLOR_BGR2LAB).astype(np.float32) for x in (A,b)]
print('A',la.reshape(-1,3).mean(0).round(1),la.reshape(-1,3).std(0).round(1),'B',lb.reshape(-1,3).mean(0).round(1),lb.reshape(-1,3).std(0).round(1))
m1,s1=la.reshape(-1,3).mean(0),la.reshape(-1,3).std(0); m2,s2=lb.reshape(-1,3).mean(0),lb.reshape(-1,3).std(0)
t=(lb-m2)*np.clip(s1/s2,.8,1.35)+m1; o=lb*.35+t*.65; o=cv2.cvtColor(np.clip(o,0,255).astype(np.uint8),cv2.COLOR_LAB2BGR)
o=cv2.addWeighted(o,1.25,cv2.GaussianBlur(o,(0,0),1.6),-.25,0); cv2.imencode('.jpg',o,[cv2.IMWRITE_JPEG_QUALITY,94])[1].tofile(D+'p5b_mural.jpg')
cv2.imwrite('/tmp/mu2b.jpg',cv2.resize(np.vstack([A if A.shape[1]==w else cv2.resize(A,(w,h)),o]),None,fx=.6,fy=.6,interpolation=cv2.INTER_AREA))
