// lat/lon to metres east/south of Greenford Station (British National Grid). Same maths as the original Greenford builder.
const {sin,cos,tan,atan2,sqrt,hypot,PI}=Math, rad=d=>d*PI/180;
export function toNationalGrid(latD,lonD){
 let lat=rad(latD),lon=rad(lonD),a=6378137,b=6356752.314245,e2=1-b*b/(a*a),nu=a/sqrt(1-e2*sin(lat)**2);
 let x=nu*cos(lat)*cos(lon),y=nu*cos(lat)*sin(lon),z=nu*(1-e2)*sin(lat);
 const tx=-446.448,ty=125.157,tz=-542.06,s=1+20.4894e-6,[rx,ry,rz]=[-0.1502,-0.2470,-0.8421].map(v=>rad(v/3600));
 [x,y,z]=[tx+s*x-rz*y+ry*z,ty+rz*x+s*y-rx*z,tz-ry*x+rx*y+s*z];
 a=6377563.396;b=6356256.909;e2=1-b*b/(a*a);const p=hypot(x,y);lat=atan2(z,p*(1-e2));
 for(let i=0;i<8;i++){nu=a/sqrt(1-e2*sin(lat)**2);lat=atan2(z+e2*nu*sin(lat),p)} lon=atan2(y,x);
 const f0=0.9996012717,lat0=rad(49),lon0=rad(-2),n=(a-b)/(a+b);nu=a*f0/sqrt(1-e2*sin(lat)**2);
 const rho=a*f0*(1-e2)/(1-e2*sin(lat)**2)**1.5,eta2=nu/rho-1,d=lat-lat0,q=lat+lat0;
 const m=b*f0*((1+n+1.25*n**2+1.25*n**3)*d-(3*n+3*n**2+21/8*n**3)*sin(d)*cos(q)+15/8*(n**2+n**3)*sin(2*d)*cos(2*q)-35/24*n**3*sin(3*d)*cos(3*q));
 const t2=tan(lat)**2,c=cos(lat),l=lon-lon0;
 return [400000+nu*c*l+nu/6*c**3*(nu/rho-t2)*l**3+nu/120*c**5*(5-18*t2+t2**2+14*eta2-58*t2*eta2)*l**5,
  m-100000+nu/2*sin(lat)*c*l**2+nu/24*sin(lat)*c**3*(5-t2+9*eta2)*l**4+nu/720*sin(lat)*c**5*(61-58*t2+t2**2)*l**6];
}
const O=toNationalGrid(51.5421177,-0.3447996);
export const toWorld=(lat,lon)=>{const [e,n]=toNationalGrid(lat,lon);return [e-O[0],O[1]-n]}; // [x east, z south]
