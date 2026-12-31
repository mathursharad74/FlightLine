"""Unreal editor script: original runway-aligned paving and matte paint only."""
import unreal as u
from pathlib import Path
import json
R=Path(__file__).resolve().parents[1]
E=u.MaterialEditingLibrary
dest='/Game/Flightline/Textures'
for file,name,gray in [('runway-paving.png','T_RunwayPaving',False),('runway-rubber.png','T_RunwayRubber',True)]:
    task=u.AssetImportTask()
    for k,v in dict(filename=str(R/'SourceAssets/SurfaceTextures'/file),destination_path=dest,destination_name=name,automated=True,replace_existing=True,save=True).items():task.set_editor_property(k,v)
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task]);t=u.load_asset(dest+'/'+name);assert t
    for k,v in dict(srgb=not gray,compression_settings=u.TextureCompressionSettings.TC_GRAYSCALE if gray else u.TextureCompressionSettings.TC_DEFAULT,mip_gen_settings=u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE,filter=u.TextureFilter.TF_DEFAULT,address_x=u.TextureAddress.TA_CLAMP if gray else u.TextureAddress.TA_WRAP,address_y=u.TextureAddress.TA_CLAMP if gray else u.TextureAddress.TA_WRAP).items():t.set_editor_property(k,v)
    assert u.EditorAssetLibrary.save_loaded_asset(t,False)

def material(name,paint=False):
    path='/Game/Flightline/Materials/'+name
    m=u.load_asset(path) or u.AssetToolsHelpers.get_asset_tools().create_asset(name,'/Game/Flightline/Materials',u.Material,u.MaterialFactoryNew())
    assert m;E.delete_all_material_expressions(m)
    m.set_editor_property('shading_model',u.MaterialShadingModel.MSM_DEFAULT_LIT)
    m.set_editor_property('blend_mode',u.BlendMode.BLEND_OPAQUE)
    def n(c):return E.create_material_expression(m,c)
    def link(a,p,b,q):assert E.connect_material_expressions(a,p,b,q),(p,q)
    def scalar(v):a=n(u.MaterialExpressionConstant);a.set_editor_property('r',v);return a
    def mul(a,b):v=n(u.MaterialExpressionMultiply);link(a,'',v,'A');link(b,'',v,'B');return v
    def lerp(a,b,t):v=n(u.MaterialExpressionLinearInterpolate);v.set_editor_property('const_a',a);v.set_editor_property('const_b',b);link(t,'',v,'Alpha');return v
    def sample(name,uv,gray=False):
        t=n(u.MaterialExpressionTextureSample);t.set_editor_property('texture',u.load_asset(dest+'/'+name));t.set_editor_property('sampler_type',u.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE if gray else u.MaterialSamplerType.SAMPLERTYPE_COLOR);link(uv,'',t,'');return t
    pos=n(u.MaterialExpressionWorldPosition);xy=n(u.MaterialExpressionComponentMask)
    for k,v in dict(r=True,g=True,b=False,a=False).items():xy.set_editor_property(k,v)
    link(pos,'',xy,'')
    aggregate=sample('T_AsphaltAggregate',mul(xy,scalar(1/400)))
    if paint:
        # Original paint geometry remains intact; no alpha holes or extra decals.
        base=lerp(.58,.84,aggregate);rough=scalar(.94)
    else:
        uv=n(u.MaterialExpressionTextureCoordinate)
        dimensions=n(u.MaterialExpressionVectorParameter);dimensions.set_editor_property('parameter_name','RunwayDimensions');dimensions.set_editor_property('default_value',u.LinearColor(45/32,1800/32,0,0))
        rg=n(u.MaterialExpressionComponentMask)
        for k,v in dict(r=True,g=True,b=False,a=False).items():rg.set_editor_property(k,v)
        link(dimensions,'',rg,'')
        paving=sample('T_RunwayPaving',mul(uv,rg))
        rubber=sample('T_RunwayRubber',uv,True)
        wear=n(u.MaterialExpressionScalarParameter);wear.set_editor_property('parameter_name','RunwayWear');wear.set_editor_property('default_value',0)
        used=mul(rubber,wear)
        base=mul(mul(mul(aggregate,paving),scalar(.095)),lerp(1,.30,used))
        rough=lerp(.96,.87,used)
    assert E.connect_material_property(base,'',u.MaterialProperty.MP_BASE_COLOR)
    assert E.connect_material_property(rough,'',u.MaterialProperty.MP_ROUGHNESS)
    assert E.connect_material_property(scalar(0),'',u.MaterialProperty.MP_SPECULAR)
    E.set_material_usage(m,u.MaterialUsage.MATUSAGE_NANITE);E.recompile_material(m)
    assert u.EditorAssetLibrary.save_loaded_asset(m,False)
material('M_RunwayAsphalt')
material('M_RunwayPaint',True)
(R/'Saved/Validation/RunwayTexture-20261218/material-import.json').write_text(json.dumps({'saved':True,'materials':['M_RunwayAsphalt','M_RunwayPaint'],'asphalt_samples':3,'paint_samples':1,'animated':False,'normals':False,'extra_geometry':False},indent=2),encoding='utf-8')
u.log('RUNWAY_TEXTURE_MATERIALS_SAVED')
