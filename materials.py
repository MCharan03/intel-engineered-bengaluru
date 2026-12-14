"""Lightweight Panda material presets with sRGB albedo and roughness mapped to Phong."""
from panda3d.core import Material

# PBR intent values are kept together; Panda's fixed-function material uses the
# documented roughness-to-shininess mapping below on the Intel compatibility path.
PRESETS={
    "asphalt":             {"roughness":.88,"metallic":.00,"specular":.10,"ambient":.34},
    "wet_asphalt":         {"roughness":.38,"metallic":.00,"specular":.30,"ambient":.34},
    "concrete":            {"roughness":.86,"metallic":.00,"specular":.08,"ambient":.38},
    "weathered_plaster":   {"roughness":.82,"metallic":.00,"specular":.08,"ambient":.40},
    "brick":               {"roughness":.88,"metallic":.00,"specular":.06,"ambient":.36},
    "glass":               {"roughness":.16,"metallic":.02,"specular":.72,"ambient":.18},
    "vehicle_paint":       {"roughness":.28,"metallic":.20,"specular":.42,"ambient":.84},
    "rubber":              {"roughness":.76,"metallic":.00,"specular":.12,"ambient":.40},
    "fabric":              {"roughness":.91,"metallic":.00,"specular":.04,"ambient":.43},
    "vegetation":          {"roughness":.79,"metallic":.00,"specular":.08,"ambient":.42},
    "soil":                {"roughness":.94,"metallic":.00,"specular":.03,"ambient":.39},
    "water":               {"roughness":.25,"metallic":.00,"specular":.48,"ambient":.34},
}

def make_material(name, wetness=0.0):
    values=PRESETS[name]
    wetness=max(0.0,min(1.0,float(wetness)))
    roughness=values["roughness"]*(1.0-.52*wetness)
    specular=values["specular"]+(.24*wetness)
    material=Material(name.replace("_"," "))
    material.setDiffuse((1,1,1,1))
    material.setAmbient((values["ambient"],)*3+(1,))
    material.setSpecular((specular,)*3+(1,))
    material.setShininess(max(3.0,min(96.0,2.0/(roughness*roughness))))
    return material

def apply(node, name, priority=2, wetness=0.0):
    material=make_material(name,wetness)
    node.setMaterial(material,priority)
    return material
