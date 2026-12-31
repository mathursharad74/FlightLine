"""Unreal Python: original precipitation and procedural windshield water materials."""
import unreal as u
folder='/Game/Flightline/Materials'
e=u.MaterialEditingLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
# UE5.8 MaterialEditingLibrary::GetExpressionInputByName treats an empty input
# name as pin zero. ComponentMask's visible "Input" label is shortened away.
# Check every link: failed graph wiring must abort preparation, not cook fallback glass.
def link(source,output,destination,input_name):
    if not e.connect_material_expressions(source,output,destination,input_name):
        actual=list(e.get_material_expression_input_names(destination))
        raise RuntimeError(f'Material link failed: {source.get_name()}[{output}] -> {destination.get_name()}[{input_name}]; available inputs={actual}')

def property_link(source,output,prop):
    if not e.connect_material_property(source,output,prop):
        raise RuntimeError(f'Material property link failed: {source.get_name()}[{output}] -> {prop}')

def compile_and_save(mat):
    # UE5.8 RecompileMaterial returns GetCompileErrors() for its current RHI resource.
    # NullRHI can lack a resource, so an empty list does not certify cooked SM6 shaders.
    errors=list(e.recompile_material(mat))
    if errors:raise RuntimeError(f'Material compilation failed for {mat.get_path_name()}: '+ '; '.join(str(x) for x in errors))
    if not u.EditorAssetLibrary.save_loaded_asset(mat,False):
        raise RuntimeError('Material save failed: '+mat.get_path_name())
    u.log('Graph links checked; active-RHI compile errors empty: '+mat.get_path_name()+'. Target-platform cook and packaged visual checks remain required.')
def material(name):
    m=u.load_asset(folder+'/'+name)
    if not m:m=tools.create_asset(name,folder,u.Material,u.MaterialFactoryNew())
    e.delete_all_material_expressions(m)
    return m
def node(m,kind):return e.create_material_expression(m,kind,0,0)
def parameter(m,name,value):
    p=node(m,u.MaterialExpressionScalarParameter);p.set_editor_property('parameter_name',name);p.set_editor_property('default_value',value);return p
def custom(m,code,inputs,output):
    c=node(m,u.MaterialExpressionCustom);c.set_editor_property('code',code);c.set_editor_property('output_type',output)
    rows=[]
    for name in inputs:
        row=u.CustomInput();row.set_editor_property('input_name',name);rows.append(row)
    c.set_editor_property('inputs',rows)
    for name,source in inputs.items():link(source,'',c,name)
    return c
for name,speed,color,opacity in [('M_WeatherRain',1800,(.55,.64,.72),.20),('M_WeatherSnow',180,(.83,.88,.92),.75)]:
    m=material(name);m.set_editor_property('blend_mode',u.BlendMode.BLEND_TRANSLUCENT);m.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT);m.set_editor_property('two_sided',True)
    e.set_material_usage(m,u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    intensity=parameter(m,'Intensity',0)
    alpha=node(m,u.MaterialExpressionMultiply);alpha.set_editor_property('const_b',opacity);link(intensity,'',alpha,'A');property_link(alpha,'',u.MaterialProperty.MP_OPACITY)
    c=node(m,u.MaterialExpressionConstant3Vector);c.set_editor_property('constant',u.LinearColor(*color,1));inverse=node(m,u.MaterialExpressionEyeAdaptationInverse);pins=list(e.get_material_expression_input_names(inverse));link(c,'',inverse,str(pins[0]));property_link(inverse,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
    wind=node(m,u.MaterialExpressionVectorParameter);wind.set_editor_property('parameter_name','Wind');wind.set_editor_property('default_value',u.LinearColor(0,0,0,1))
    amount=parameter(m,'WindAmount',0);knots=parameter(m,'WindKnots',0);time=node(m,u.MaterialExpressionTime);phase=node(m,u.MaterialExpressionPerInstanceRandom);position=node(m,u.MaterialExpressionObjectPositionWS);origin=node(m,u.MaterialExpressionActorPositionWS)
    wpo=custom(m,f'float z=Position.z-Origin.z;float fall=6000-fmod(Time*{speed}.0+Phase*12000,12000)-z;float drift=150*Amount*sin(Time*(.7+Knots*.02)+Phase*12);return float3(Wind.xy*drift,fall);',{'Position':position,'Origin':origin,'Time':time,'Phase':phase,'Wind':wind,'Amount':amount,'Knots':knots},u.CustomMaterialOutputType.CMOT_FLOAT3)
    property_link(wpo,'',u.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    compile_and_save(m)

# Preserve the restrained glass baseline when RainIntensity is zero.
m=material('M_C172Window');m.set_editor_property('blend_mode',u.BlendMode.BLEND_TRANSLUCENT);m.set_editor_property('shading_model',u.MaterialShadingModel.MSM_DEFAULT_LIT);m.set_editor_property('two_sided',True)
uv=node(m,u.MaterialExpressionTextureCoordinate);time=node(m,u.MaterialExpressionTime);rain=parameter(m,'RainIntensity',0)
water=custom(m,'''float2 s=UV*float2(55,36);float2 cell=floor(s);float2 p=frac(s)-.5;float h=frac(sin(dot(cell,float2(127.1,311.7)))*43758.5453);float drop=exp(-dot(p/float2(.14,.23),p/float2(.14,.23))*2)*step(h,Rain*.85);float2 q=float2(frac(UV.x*31)-.5,frac(UV.y*8+Time*.18+h)-.5);float drip=exp(-dot(q/float2(.065,.32),q/float2(.065,.32))*2)*step(h,Rain*.45);float height=Rain*(drop+drip*.6);return float4(normalize(float3(clamp(ddx(height)*.7,-.15,.15),clamp(ddy(height)*.7,-.15,.15),1)),height);''',{'UV':uv,'Time':time,'Rain':rain},u.CustomMaterialOutputType.CMOT_FLOAT4)
normal=node(m,u.MaterialExpressionComponentMask);normal.set_editor_property('r',True);normal.set_editor_property('g',True);normal.set_editor_property('b',True);normal.set_editor_property('a',False);link(water,'',normal,'');property_link(normal,'',u.MaterialProperty.MP_NORMAL)
height=node(m,u.MaterialExpressionComponentMask);height.set_editor_property('r',False);height.set_editor_property('g',False);height.set_editor_property('b',False);height.set_editor_property('a',True);link(water,'',height,'')
color=node(m,u.MaterialExpressionConstant3Vector);color.set_editor_property('constant',u.LinearColor(.8,.9,1,1));property_link(color,'',u.MaterialProperty.MP_BASE_COLOR)
for prop,value in [(u.MaterialProperty.MP_ROUGHNESS,.12),(u.MaterialProperty.MP_SPECULAR,.1)]:
    n=node(m,u.MaterialExpressionConstant);n.set_editor_property('r',value);property_link(n,'',prop)
fresnel=node(m,u.MaterialExpressionFresnel);edge=node(m,u.MaterialExpressionMultiply);edge.set_editor_property('const_b',.025);link(fresnel,'',edge,'A');base=node(m,u.MaterialExpressionAdd);base.set_editor_property('const_b',.002);link(edge,'',base,'A')
drops=node(m,u.MaterialExpressionMultiply);drops.set_editor_property('const_b',.12);link(height,'',drops,'A');alpha=node(m,u.MaterialExpressionAdd);link(base,'',alpha,'A');link(drops,'',alpha,'B');property_link(alpha,'',u.MaterialProperty.MP_OPACITY)
compile_and_save(m)
u.log('Original GPU rain/snow and windshield droplets saved; dry baseline retained.')

# Native volumetric cloud source is bundled with the installed Unreal Engine.
# These scalar names/defaults were read from the asset in a NullRHI reflection commandlet:
# Layout_CloudGlobalScale256, Cloud_GlobalCoverage-.2, Cloud_GlobalDensity.008,
# StormClouds0, Storm_LightningTexScale6. Engine assets are Unreal-licensed, not CC0.
base_path=folder+'/M_WeatherCloud'
base=u.load_asset(base_path)
if not base:
    base=u.EditorAssetLibrary.duplicate_asset('/Engine/EngineSky/VolumetricClouds/m_SimpleVolumetricCloud',base_path)
if not base:raise RuntimeError('Bundled engine volumetric-cloud material unavailable')
names=[str(x) for x in e.get_scalar_parameter_names(base)]
for required in ['Cloud_GlobalCoverage','Cloud_GlobalDensity','StormClouds']:
    if required not in names:raise RuntimeError('Engine cloud contract changed: missing '+required)
instance=u.load_asset(folder+'/MI_WeatherCloud')
if not instance:instance=tools.create_asset('MI_WeatherCloud',folder,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
e.set_material_instance_parent(instance,base)
# The ENGINE DEFAULT INSTANCE (not bare base material) supplies four essential
# weather/height/noise texture overrides. Verified by read-only UE reflection.
# Omitting these produced a loaded volume material but an empty-looking sky.
for parameter_name,asset_name in {
    'Layout_CloudHeightProfile':'T_Profile_08',
    'Layout_CloudGlobalPattern':'T_CloudPattern',
    'Layout_GlobalCloudMask':'T_CloudMask',
    'Noise_Texture3D':'VT_PerlinWorley_Balanced',
}.items():
    texture=u.load_asset('/Engine/EngineSky/VolumetricClouds/'+asset_name)
    if not texture:raise RuntimeError('Native cloud texture missing: '+asset_name)
    # UE5.8's implementation initializes bResult=false and never sets it true,
    # even after SetTextureParameterValueEditorOnly and UpdateMaterialInstance.
    # Verify the actual material state with the getter instead of its broken bool.
    e.set_material_instance_texture_parameter_value(instance,parameter_name,texture)
    assigned=e.get_material_instance_texture_parameter_value(instance,parameter_name)
    if not assigned or assigned.get_path_name()!=texture.get_path_name():
        raise RuntimeError('Native cloud texture assignment readback failed: '+parameter_name)
e.set_material_instance_scalar_parameter_value(instance,'Cloud_GlobalCoverage',-.2)
e.set_material_instance_scalar_parameter_value(instance,'Cloud_GlobalDensity',.008)
e.set_material_instance_scalar_parameter_value(instance,'StormClouds',0)
u.EditorAssetLibrary.save_loaded_asset(base,False)
u.EditorAssetLibrary.save_loaded_asset(instance,False)
u.log('Project volumetric cloud material and instance saved; native engine noise dependencies retained for cooking.')

# Wet asphalt preserves the established PBR maps when dry, then darkens and smooths.
asphalt=u.load_asset(folder+'/M_Asphalt')
if asphalt:
    maps=[u.load_asset('/Game/Flightline/Pbr/T_asphalt_02_'+suffix) for suffix in ['color','normal','roughness']]
    if not all(maps):raise RuntimeError('Existing asphalt PBR source maps missing; refusing destructive replacement')
    e.delete_all_material_expressions(asphalt)
    wet=parameter(asphalt,'WeatherWetness',0)
    samples=[]
    for index,tex in enumerate(maps):
        sample=node(asphalt,u.MaterialExpressionTextureSample);sample.set_editor_property('texture',tex)
        sample.set_editor_property('sampler_type',[u.MaterialSamplerType.SAMPLERTYPE_COLOR,u.MaterialSamplerType.SAMPLERTYPE_NORMAL,u.MaterialSamplerType.SAMPLERTYPE_MASKS][index]);samples.append(sample)
    dark=node(asphalt,u.MaterialExpressionLinearInterpolate);dark.set_editor_property('const_a',1);dark.set_editor_property('const_b',.62);link(wet,'',dark,'Alpha')
    color=node(asphalt,u.MaterialExpressionMultiply);link(samples[0],'RGB',color,'A');link(dark,'',color,'B');property_link(color,'',u.MaterialProperty.MP_BASE_COLOR)
    rough=node(asphalt,u.MaterialExpressionLinearInterpolate);rough.set_editor_property('const_b',.08);link(samples[2],'R',rough,'A');link(wet,'',rough,'Alpha');property_link(rough,'',u.MaterialProperty.MP_ROUGHNESS)
    property_link(samples[1],'RGB',u.MaterialProperty.MP_NORMAL)
    compile_and_save(asphalt)




