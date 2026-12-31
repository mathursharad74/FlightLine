"""Unreal editor script: original leaf texture/materials and source exclusions."""
import json, math, struct, zlib
from pathlib import Path
import unreal as u
root=Path(u.Paths.project_dir()).resolve()
source=root/'SourceAssets/Massachusetts/vegetation';source.mkdir(parents=True,exist_ok=True)
def png(path,width,height,pixels):
    def chunk(kind,data):return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
    rows=b''.join(b'\0'+pixels[y*width*4:(y+1)*width*4] for y in range(height))
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(rows,9))+chunk(b'IEND',b''))
pixels=bytearray()
for y in range(256):
    t=(y+.5)/256
    width=(math.sin(math.pi*t)**.78)*.8*(1+.055*math.sin(t*math.pi*27))
    for x in range(256):
        sx=(x+.5-128)/128
        alpha=255 if abs(sx)<width and .02<t<.98 else 0
        vein=math.exp(-(sx/.018)**2)*.3+math.exp(-((abs(sx)-((t*8)%1)*width)/.035)**2)*.075
        variation=.06*math.sin(x*1.13+y*.72)+.04*math.sin(x*.1-y*.19)
        pixels.extend((int(52+variation*50+vein*70),int(102+variation*100+vein*110),int(29+variation*25+vein*40),alpha))
leaf=source/'original-ma-leaf.png';png(leaf,256,256,pixels)
bark_pixels=bytearray()
for y in range(128):
    for x in range(128):
        grain=math.sin(x*math.pi*2/128*11+.3*math.sin(y*.12))*.15+math.sin(x*math.pi*2/128*29+.17*math.sin(y*.23))*.07
        furrow=max(0,math.sin(x*math.pi*2/128*7+.23*math.sin(y*.1)))**12*.3
        shade=1+grain-furrow
        bark_pixels.extend((int(99*shade),int(73*shade),int(46*shade),255))
bark=source/'original-ma-bark.png';png(bark,128,128,bark_pixels)
(source/'credits.json').write_text(json.dumps({'assets':[leaf.name,bark.name],'author':'Flightline project original procedural artwork','license':'CC0-1.0','method':'Original mathematical leaf silhouette, serrations, veins, bark grain and color; no copied images'},indent=2))
tools=u.AssetToolsHelpers.get_asset_tools();edit=u.MaterialEditingLibrary;folder='/Game/Flightline/Materials'
task=u.AssetImportTask()
for key,value in dict(filename=str(leaf),destination_path=folder,destination_name='T_MALeaf',automated=True,replace_existing=True,save=True).items():task.set_editor_property(key,value)
tools.import_asset_tasks([task]);texture=u.load_asset(folder+'/T_MALeaf');texture.set_editor_property('srgb',True);u.EditorAssetLibrary.save_loaded_asset(texture,False)
for key,value in dict(filename=str(bark),destination_path=folder,destination_name='T_MABark',automated=True,replace_existing=True,save=True).items():task.set_editor_property(key,value)
tools.import_asset_tasks([task]);bark_texture=u.load_asset(folder+'/T_MABark');bark_texture.set_editor_property('srgb',True);u.EditorAssetLibrary.save_loaded_asset(bark_texture,False)
def material(name,color,roughness,leaf_texture=False):
    mat=u.load_asset(folder+'/'+name) or tools.create_asset(name,folder,u.Material,u.MaterialFactoryNew())
    edit.delete_all_material_expressions(mat);mat.set_editor_property('two_sided',True)
    mat.set_editor_property('used_with_instanced_static_meshes',True)
    mat.set_editor_property('blend_mode',u.BlendMode.BLEND_MASKED if leaf_texture else u.BlendMode.BLEND_OPAQUE)
    mat.set_editor_property('shading_model',u.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE if leaf_texture else u.MaterialShadingModel.MSM_DEFAULT_LIT)
    if leaf_texture:
        sample=edit.create_material_expression(mat,u.MaterialExpressionTextureSample,-500,0);sample.set_editor_property('texture',texture)
        edit.connect_material_property(sample,'RGB',u.MaterialProperty.MP_BASE_COLOR);edit.connect_material_property(sample,'A',u.MaterialProperty.MP_OPACITY_MASK)
        subsurface=edit.create_material_expression(mat,u.MaterialExpressionConstant3Vector,-450,240);subsurface.set_editor_property('constant',u.LinearColor(.08,.19,.025,1));edit.connect_material_property(subsurface,'',u.MaterialProperty.MP_SUBSURFACE_COLOR)
    elif name=='M_MABark':
        sample=edit.create_material_expression(mat,u.MaterialExpressionTextureSample,-450,0);sample.set_editor_property('texture',bark_texture);edit.connect_material_property(sample,'RGB',u.MaterialProperty.MP_BASE_COLOR)
    else:
        c=edit.create_material_expression(mat,u.MaterialExpressionConstant3Vector,-450,0);c.set_editor_property('constant',u.LinearColor(*color,1));edit.connect_material_property(c,'',u.MaterialProperty.MP_BASE_COLOR)
    r=edit.create_material_expression(mat,u.MaterialExpressionConstant,-450,400);r.set_editor_property('r',roughness);edit.connect_material_property(r,'',u.MaterialProperty.MP_ROUGHNESS)
    edit.recompile_material(mat);u.EditorAssetLibrary.save_loaded_asset(mat,False)
material('M_MALeaf',(.12,.25,.05),.8,True);material('M_MABark',(.105,.071,.045),.96);material('M_MAGrass',(.105,.18,.04),.85)
vectors=root/'SourceAssets/Massachusetts/vectors';vectors.mkdir(parents=True,exist_ok=True)
buildings=json.loads((root/'SourceAssets/buildings-corrected.json').read_text())
rows=[{'id':b['id'],'rings':[b['points']]+b.get('holes',[])} for b in buildings]
(vectors/'building-exclusions.json').write_text(json.dumps({'buildings':rows,'scope':'Existing City of Boston corrected footprints; statewide impervious landcover additionally excludes planting.'},separators=(',',':')))
data=json.loads((root.parent/'flightline/boston-data.json').read_text())
(vectors/'runway-exclusions.json').write_text(json.dumps({'runways':data['runways'],'scope':'Existing Logan runways plus35m safety buffer at runtime; classification impervious excludes other airports.'},separators=(',',':')))
print('Original vegetation materials and',len(rows),'building exclusions prepared; no paid or map-screenshot assets.')
