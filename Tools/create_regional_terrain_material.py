import unreal as u
E=u.MaterialEditingLibrary
folder='/Game/Flightline/Materials';m=u.load_asset(folder+'/M_RegionalTerrain') or u.AssetToolsHelpers.get_asset_tools().create_asset('M_RegionalTerrain',folder,u.Material,u.MaterialFactoryNew());E.delete_all_material_expressions(m);m.set_editor_property('shading_model',u.MaterialShadingModel.MSM_DEFAULT_LIT)
def n(c):return E.create_material_expression(m,c)
def link(a,p,b,q):assert E.connect_material_expressions(a,p,b,q)
v=n(u.MaterialExpressionVertexColor);t=n(u.MaterialExpressionTextureSampleParameter2D);t.set_editor_property('parameter_name','BaseTexture');t.set_editor_property('texture',u.load_asset('/Engine/EngineResources/WhiteSquareTexture.WhiteSquareTexture'));t.set_editor_property('sampler_type',u.MaterialSamplerType.SAMPLERTYPE_COLOR)
p=n(u.MaterialExpressionScalarParameter);p.set_editor_property('parameter_name','UseImagery');p.set_editor_property('default_value',0)
tone=n(u.MaterialExpressionMultiply);tone.set_editor_property('const_b',.18);link(v,'',tone,'A')
a=n(u.MaterialExpressionMultiply);link(p,'',a,'A');link(t,'A',a,'B');lerp=n(u.MaterialExpressionLinearInterpolate);link(tone,'',lerp,'A');link(t,'RGB',lerp,'B');link(a,'',lerp,'Alpha');wet=n(u.MaterialExpressionScalarParameter);wet.set_editor_property('parameter_name','WeatherWetness');wet.set_editor_property('default_value',0)
gain=n(u.MaterialExpressionLinearInterpolate);gain.set_editor_property('const_a',1);gain.set_editor_property('const_b',.65);link(wet,'',gain,'Alpha');base=n(u.MaterialExpressionMultiply);link(lerp,'',base,'A');link(gain,'',base,'B');
# Original broad snow variation: one mipmapped texture, no normal/displacement/glitter.
pos=n(u.MaterialExpressionWorldPosition);xy=n(u.MaterialExpressionComponentMask)
for key,val in [('r',True),('g',True),('b',False),('a',False)]:xy.set_editor_property(key,val)
link(pos,'',xy,'');uv=n(u.MaterialExpressionMultiply);uv.set_editor_property('const_b',1/80000);link(xy,'',uv,'A')
noise=n(u.MaterialExpressionTextureSample);noise.set_editor_property('texture',u.load_asset('/Game/Flightline/Textures/T_AsphaltMacro'));noise.set_editor_property('sampler_type',u.MaterialSamplerType.SAMPLERTYPE_COLOR);link(uv,'',noise,'')
# Expose rock on steep measured slopes instead of painting every mountain green.
# Broad original macro texture uses normal mip filtering; no animated noise,
# displacement or high-frequency normals that could reintroduce VR shimmer.
normal=n(u.MaterialExpressionVertexNormalWS);vertical=n(u.MaterialExpressionComponentMask)
for key,val in [('r',False),('g',False),('b',True),('a',False)]:vertical.set_editor_property(key,val)
link(normal,'',vertical,'');incline=n(u.MaterialExpressionOneMinus);link(vertical,'',incline,'')
threshold=n(u.MaterialExpressionSubtract);threshold.set_editor_property('const_b',.134);link(incline,'',threshold,'A')
width=n(u.MaterialExpressionMultiply);width.set_editor_property('const_b',1/.223);link(threshold,'',width,'A')
rockmask=n(u.MaterialExpressionClamp);link(width,'',rockmask,'')
rockdark=n(u.MaterialExpressionConstant3Vector);rockdark.set_editor_property('constant',u.LinearColor(.085,.079,.067,1))
rocklight=n(u.MaterialExpressionConstant3Vector);rocklight.set_editor_property('constant',u.LinearColor(.24,.225,.20,1))
rock=n(u.MaterialExpressionLinearInterpolate);link(rockdark,'',rock,'A');link(rocklight,'',rock,'B');link(noise,'R',rock,'Alpha')
wetrock=n(u.MaterialExpressionMultiply);link(rock,'',wetrock,'A');link(gain,'',wetrock,'B')
relief=n(u.MaterialExpressionLinearInterpolate);link(base,'',relief,'A');link(wetrock,'',relief,'B');link(rockmask,'',relief,'Alpha');base=relief
shade=n(u.MaterialExpressionLinearInterpolate);shade.set_editor_property('const_a',.88);shade.set_editor_property('const_b',1);link(noise,'R',shade,'Alpha')
snowcolor=n(u.MaterialExpressionConstant3Vector);snowcolor.set_editor_property('constant',u.LinearColor(.72,.79,.84,1));snowshade=n(u.MaterialExpressionMultiply);link(snowcolor,'',snowshade,'A');link(shade,'',snowshade,'B')
snowmask=n(u.MaterialExpressionMultiply);link(v,'A',snowmask,'A');link(shade,'',snowmask,'B')
snowbase=n(u.MaterialExpressionLinearInterpolate);link(base,'',snowbase,'A');link(snowshade,'',snowbase,'B');link(snowmask,'',snowbase,'Alpha');base=snowbase

# Classified historical MassDEP coastal surface mask; original static matte color detail.
coast=n(u.MaterialExpressionTextureSampleParameter2D);coast.set_editor_property('parameter_name','CoastalSurfaceMask');coast.set_editor_property('texture',u.load_asset('/Game/Flightline/Textures/T_CoastWhite'));coast.set_editor_property('sampler_type',u.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE)
coastuse=n(u.MaterialExpressionScalarParameter);coastuse.set_editor_property('parameter_name','UseCoastalSurface');coastuse.set_editor_property('default_value',0)
detailuv=n(u.MaterialExpressionMultiply);detailuv.set_editor_property('const_b',1/1600);link(xy,'',detailuv,'A')
detail=n(u.MaterialExpressionTextureSample);detail.set_editor_property('texture',u.load_asset('/Game/Flightline/Textures/T_CoastalDetail'));detail.set_editor_property('sampler_type',u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR);link(detailuv,'',detail,'')
coastcolor=n(u.MaterialExpressionCustom);coastcolor.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT3)
inputs=[]
for name,node,port in [('Base',base,''),('Mask',coast,'R'),('Enabled',coastuse,''),('Noise',noise,'R'),('Detail',detail,'RGB'),('Rain',wet,'')]:
 i=u.CustomInput();i.set_editor_property('input_name',name);inputs.append(i)
coastcolor.set_editor_property('inputs',inputs)
coastcolor.set_editor_property('code',"float sand=saturate(Mask*2)*Enabled;float damp=saturate(max(Mask*2-1,Rain*.55));float macro=lerp(.88,1.08,Noise);float3 beach=lerp(float3(.44,.405,.33),float3(.22,.195,.15),damp)*macro*lerp(.91,1.09,Detail.r);return lerp(Base,beach,sand);")
for name,node,port in [('Base',base,''),('Mask',coast,'R'),('Enabled',coastuse,''),('Noise',noise,'R'),('Detail',detail,'RGB'),('Rain',wet,'')]:link(node,port,coastcolor,name)
base=coastcolor

# Fine vector coverage clips sea-level shores, colors elevated lakes at their own height.
shore=n(u.MaterialExpressionTextureSampleParameter2D);shore.set_editor_property('parameter_name','ShoreMask');shore.set_editor_property('texture',u.load_asset('/Game/Flightline/Textures/T_CoastWhite'));shore.set_editor_property('sampler_type',u.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE)
use=n(u.MaterialExpressionScalarParameter);use.set_editor_property('parameter_name','UseShoreMask');use.set_editor_property('default_value',0)
sea=n(u.MaterialExpressionScalarParameter);sea.set_editor_property('parameter_name','SeaClip');sea.set_editor_property('default_value',1)
clipuse=n(u.MaterialExpressionMultiply);link(use,'',clipuse,'A');link(sea,'',clipuse,'B');coverage=n(u.MaterialExpressionLinearInterpolate);coverage.set_editor_property('const_a',1);link(shore,'',coverage,'B');link(clipuse,'',coverage,'Alpha');visible=n(u.MaterialExpressionScalarParameter);visible.set_editor_property('parameter_name','TerrainVisible');visible.set_editor_property('default_value',1);opacity=n(u.MaterialExpressionMultiply);link(coverage,'',opacity,'A');link(visible,'',opacity,'B');assert E.connect_material_property(opacity,'',u.MaterialProperty.MP_OPACITY_MASK);m.set_editor_property('blend_mode',u.BlendMode.BLEND_MASKED)
notsea=n(u.MaterialExpressionOneMinus);link(sea,'',notsea,'');lakeuse=n(u.MaterialExpressionMultiply);link(use,'',lakeuse,'A');link(notsea,'',lakeuse,'B');watercolor=n(u.MaterialExpressionConstant3Vector);watercolor.set_editor_property('constant',u.LinearColor(.008,.027,.042,1));shoreblend=n(u.MaterialExpressionLinearInterpolate);link(watercolor,'',shoreblend,'A');link(base,'',shoreblend,'B');link(shore,'',shoreblend,'Alpha');final=n(u.MaterialExpressionLinearInterpolate);link(base,'',final,'A');link(shoreblend,'',final,'B');link(lakeuse,'',final,'Alpha');assert E.connect_material_property(final,'',u.MaterialProperty.MP_BASE_COLOR)
for prop,value in [(u.MaterialProperty.MP_ROUGHNESS,.95),(u.MaterialProperty.MP_SPECULAR,.12)]:
 c=n(u.MaterialExpressionConstant);c.set_editor_property('r',value)
 if prop==u.MaterialProperty.MP_ROUGHNESS:
  blend=n(u.MaterialExpressionLinearInterpolate);blend.set_editor_property('const_b',.75);link(c,'',blend,'A');link(wet,'',blend,'Alpha');c=blend
 matte=n(u.MaterialExpressionLinearInterpolate);matte.set_editor_property('const_b',.99 if prop==u.MaterialProperty.MP_ROUGHNESS else .02);link(c,'',matte,'A');link(snowmask,'',matte,'Alpha');c=matte
 assert E.connect_material_property(c,'',prop)
# Shared water reflection, using existing fine-mask lakes and coarse source-water
# vertex class. No height, source-mask, snow-alpha or shore geometry changes.
import runpy
from pathlib import Path
helper=runpy.run_path(str(Path(__file__).resolve().parent/'water_material_nodes.py'))
def multiply(a,b):
 out=n(u.MaterialExpressionMultiply);link(a,'',out,'A');link(b,'',out,'B');return out
def inverse(a):
 out=n(u.MaterialExpressionOneMinus);link(a,'',out,'');return out
coarse=n(u.MaterialExpressionCustom);coarse.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT1);i=u.CustomInput();i.set_editor_property('input_name','V');coarse.set_editor_property('inputs',[i]);coarse.set_editor_property('code','return (1-smoothstep(.08,.10,V.g))*smoothstep(.09,.10,V.b);');link(v,'',coarse,'V')
shoremono=n(u.MaterialExpressionComponentMask)
for key,val in [('r',True),('g',False),('b',False),('a',False)]:shoremono.set_editor_property(key,val)
link(shore,'',shoremono,'')
fine=multiply(lakeuse,inverse(shoremono));fallback=multiply(coarse,inverse(use));watermask=n(u.MaterialExpressionMax);link(fine,'',watermask,'A');link(fallback,'',watermask,'B')
waterout=helper['water'](m,watermask);assert E.connect_material_property(waterout,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
landbase=multiply(final,inverse(watermask));assert E.connect_material_property(landbase,'',u.MaterialProperty.MP_BASE_COLOR)
# Engine specular is disabled on lake pixels: reflected sky/sun is already in
# the deterministic water branch, avoiding a second stochastic highlight path.
nonwater=multiply(c,inverse(watermask));assert E.connect_material_property(nonwater,'',u.MaterialProperty.MP_SPECULAR)
errors=list(E.recompile_material(m))
if errors:raise RuntimeError(str(errors))
assert u.EditorAssetLibrary.save_loaded_asset(m,False)
u.log('REGIONAL_TERRAIN_MATERIAL_SAVED')
