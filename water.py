"""Depth surface triangulated on the scientific grid, clipped at the wet edge."""
from panda3d.core import Geom, GeomNode, GeomTriangles, GeomVertexData, GeomVertexFormat, GeomVertexWriter, Shader

_SHADER = None

def water_shader():
    global _SHADER
    if _SHADER is None:
        _SHADER=Shader.make(Shader.SL_GLSL, """
#version 130
uniform mat4 p3d_ModelViewProjectionMatrix;
in vec4 p3d_Vertex;
in vec4 p3d_Color;
out vec3 position;
out vec4 sediment;
void main() {
    position = p3d_Vertex.xyz;
    sediment = p3d_Color;
    gl_Position = p3d_ModelViewProjectionMatrix * p3d_Vertex;
}
""", """
#version 130
in vec3 position;
in vec4 sediment;
uniform float osg_FrameTime;
uniform vec3 observer;
uniform float quality;
uniform float stormIntensity;
out vec4 frag;
float hash(vec2 p) {
    vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));
    q+=dot(q,q.yzx+33.33);
    return fract((q.x+q.y)*q.z);
}
float noise(vec2 p) {
    vec2 cell=floor(p),f=fract(p);
    f=f*f*(3.-2.*f);
    return mix(mix(hash(cell),hash(cell+vec2(1,0)),f.x),
               mix(hash(cell+vec2(0,1)),hash(cell+vec2(1,1)),f.x),f.y);
}
void main() {
    float t=osg_FrameTime;
    vec2 p=position.xy;
    float depth=clamp((.39-sediment.r)/.16,0.,1.);
    float swell=noise(p*1.35+vec2(t*.17,.11*t));
    float chop=quality<.5 ? swell : noise(p*vec2(3.1,7.4)+vec2(swell,t*.48));
    float fine=quality>1.5 ? noise(p*vec2(9.,14.)+vec2(-t*.31,t*.39)) : .5;
    vec2 wave=p*vec2(1.15,1.80)+vec2(.3,.2);
    vec2 id=floor(wave);
    float seed=hash(id);
    float phase=fract(t*.78+seed);
    vec2 local=fract(wave)-.30-.40*vec2(seed,hash(id+18.));
    float ring=(1.-smoothstep(.009,.036,abs(length(local)-phase*.27)))*(1.-phase);
    vec3 eye=normalize(observer-position);
    vec3 normal=normalize(vec3(.10*(chop-.5)+.025*(fine-.5),.10*(swell-.5)+.04*ring,1.));
    float grazing=pow(1.-clamp(dot(normal,eye),0.,1.),3.);
    vec3 ray=reflect(-eye,normal);
    float skyline=smoothstep(.13,.34,ray.z+.12*noise(ray.xy*13.));
    vec3 reflection=mix(vec3(.075,.12,.105),vec3(.36,.43,.42),skyline);
    float sediment_noise=noise(p*vec2(1.7,3.2)+vec2(t*.025,0.));
    vec3 shallow=mix(vec3(.12,.20,.14),vec3(.16,.22,.15),sediment_noise);
    vec3 deep=mix(vec3(.045,.12,.10),vec3(.075,.15,.12),sediment_noise);
    vec3 body=mix(shallow,deep,smoothstep(.03,.9,depth));
    float shore=(1.-smoothstep(.0,.13,depth))*(.45+.55*noise(p*5.));
    vec3 colour=mix(body,reflection,.06+.30*grazing);
    colour=mix(colour,vec3(.58,.57,.46),shore*.34);
    colour+=.026*ring*(.12+.88*stormIntensity);
    colour+=.012*(fine-.5)*quality;
    frag=vec4(colour,1.);
}
""")
    return _SHADER

def surface(parent, field, ground, epoch=0):
    data=GeomVertexData("runoff",GeomVertexFormat.getV3c4(),Geom.UHStatic)
    vertices=GeomVertexWriter(data,"vertex")
    colours=GeomVertexWriter(data,"color")
    faces=GeomTriangles(Geom.UHStatic)
    def point(i,j):
        x=-22+(i+.5)*44/15
        y=-42+(j+.5)*124/15
        return (x,y,float(field[j][i]))
    def triangle(points):
        poly=[]
        for a,b in zip(points,points[1:]+points[:1]):
            if a[2]>=.004: poly.append(a)
            if (a[2]>=.004)!=(b[2]>=.004):
                t=(.004-a[2])/(b[2]-a[2])
                poly.append(tuple(x+(y-x)*t for x,y in zip(a,b)))
        start=data.getNumRows()
        for x,y,d in poly:
            vertices.addData3(x,y,ground(x,y)+d+.012)
            k=min(1,d/.25)
            colours.addData4(.39-.16*k,.42-.13*k,.37-.09*k,1)
        for i in range(1,len(poly)-1): faces.addVertices(start,start+i,start+i+1)
    for j in range(14):
        for i in range(14):
            a,b,c,d=point(i,j),point(i+1,j),point(i+1,j+1),point(i,j+1)
            triangle([a,b,c]); triangle([a,c,d])
    geom=Geom(data); geom.addPrimitive(faces)
    node=GeomNode("Storm accumulation");node.addGeom(geom)
    np=parent.attachNewNode(node);np.setTwoSided(True);np.setShader(water_shader())
    return np
