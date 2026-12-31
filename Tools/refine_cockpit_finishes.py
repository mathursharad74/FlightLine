"""Create fine-grain soft-touch and molded-plastic finishes from existing CC0 maps.

Does not replace glass, gauge atlas or original upholstery materials.
Run with Unreal Editor Python; only the two named materials are updated.
"""
import unreal as u

folder = '/Game/Flightline/Materials'
edit = u.MaterialEditingLibrary
assets = u.AssetToolsHelpers.get_asset_tools()
normal = u.load_asset(folder + '/T_C172_fabric_leather_02_nor_gl')
if not normal:
    # Manifest-derived asset names can vary with the staged source filename.
    candidates = [p for p in u.EditorAssetLibrary.list_assets(folder, False, False)
                  if 'fabric_leather_02' in p and 'nor_gl' in p]
    if len(candidates) != 1:
        raise RuntimeError('Expected one existing CC0 leather normal map: ' + str(candidates))
    normal = u.load_asset(candidates[0])

for name, roughness, grain in [('M_C172SoftTouch', .78, .065), ('M_C172ControlPlastic', .48, .035)]:
    mat = u.load_asset(folder + '/' + name)
    if not mat:
        mat = assets.create_asset(name, folder, u.Material, u.MaterialFactoryNew())
    edit.delete_all_material_expressions(mat)
    mat.set_editor_property('shading_model', u.MaterialShadingModel.MSM_DEFAULT_LIT)
    mat.set_editor_property('two_sided', True)
    def node(kind, x, y):
        return edit.create_material_expression(mat, kind, x, y)
    color = node(u.MaterialExpressionVectorParameter, -600, 0)
    color.set_editor_property('parameter_name', 'Color')
    color.set_editor_property('default_value', u.LinearColor(.025, .028, .032, 1))
    edit.connect_material_property(color, 'RGB', u.MaterialProperty.MP_BASE_COLOR)
    for prop, value in [(u.MaterialProperty.MP_ROUGHNESS, roughness),
                        (u.MaterialProperty.MP_METALLIC, 0), (u.MaterialProperty.MP_SPECULAR, .28)]:
        scalar = node(u.MaterialExpressionConstant, -300, 180)
        scalar.set_editor_property('r', value)
        edit.connect_material_property(scalar, '', prop)
    uv = node(u.MaterialExpressionTextureCoordinate, -800, 350)
    uv.set_editor_property('u_tiling', 10)
    uv.set_editor_property('v_tiling', 10)
    sample = node(u.MaterialExpressionTextureSample, -600, 350)
    sample.set_editor_property('texture', normal)
    sample.set_editor_property('sampler_type', u.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    edit.connect_material_expressions(uv, '', sample, 'Coordinates')
    flat = node(u.MaterialExpressionConstant3Vector, -600, 520)
    flat.set_editor_property('constant', u.LinearColor(0, 0, 1, 1))
    blend = node(u.MaterialExpressionLinearInterpolate, -300, 350)
    blend.set_editor_property('const_alpha', grain)
    edit.connect_material_expressions(flat, '', blend, 'A')
    edit.connect_material_expressions(sample, 'RGB', blend, 'B')
    edit.connect_material_property(blend, '', u.MaterialProperty.MP_NORMAL)
    edit.recompile_material(mat)
    u.EditorAssetLibrary.save_loaded_asset(mat, False)
    u.log('Refined cockpit finish saved: ' + name)
