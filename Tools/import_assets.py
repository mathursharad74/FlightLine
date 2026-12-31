"""Execute inside Unreal Editor Python: py "<project>/Tools/import_assets.py"."""
import hashlib
import json
from pathlib import Path
import unreal


def main():
    project = Path(unreal.Paths.project_dir()).resolve()
    source = project / 'SourceAssets'
    manifest = json.loads((source / 'migration-manifest.json').read_text('utf-8'))
    tasks = []
    # Validate every file before mutating the Unreal asset database.
    for row in manifest['textures']:
        path = (source / row['file']).resolve()
        if source.resolve() not in path.parents:
            raise RuntimeError('Source escaped project folder')
        if hashlib.sha256(path.read_bytes()).hexdigest() != row['sha256']:
            raise RuntimeError('Source hash mismatch: ' + row['file'])
        task = unreal.AssetImportTask()
        for key, value in dict(filename=str(path), destination_path=row['destination'], destination_name=row['name'],
                               automated=True, replace_existing=True, save=True).items():
            task.set_editor_property(key, value)
        tasks.append(task)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    report = []
    for row, task in zip(manifest['textures'], tasks):
        paths = task.get_editor_property('imported_object_paths')
        if not paths:
            raise RuntimeError('Importer produced no asset: ' + row['file'])
        for path in paths:
            texture = unreal.EditorAssetLibrary.load_asset(path)
            if row['role'] == 'normal':
                texture.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP)
                texture.set_editor_property('srgb', False)
                # Poly Haven sources explicitly use nor_gl (OpenGL +Y).
                texture.set_editor_property('flip_green_channel', True)
            elif row['role'] == 'roughness':
                texture.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_MASKS)
                texture.set_editor_property('srgb', False)
            elif row['role'] == 'color':
                texture.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_DEFAULT)
                texture.set_editor_property('srgb', True)
            unreal.EditorAssetLibrary.save_loaded_asset(texture, only_if_is_dirty=False)
            report.append(dict(source=row['file'], asset=path, role=row['role']))
    saved = project / 'Saved'
    saved.mkdir(exist_ok=True)
    (saved / 'Flightline-asset-import.json').write_text(json.dumps(dict(imported=report, count=len(report)), indent=2), encoding='utf-8')
    # Create only if absent; preserve subsequent hand-authored level work.
    map_path = '/Game/Flightline/Maps/Logan'
    if not unreal.EditorAssetLibrary.does_asset_exist(map_path):
        unreal.EditorAssetLibrary.make_directory('/Game/Flightline/Maps')
        levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        if not levels.new_level(map_path):
            raise RuntimeError('Could not create Logan bootstrap level')
        if not levels.save_current_level():
            raise RuntimeError('Could not save Logan bootstrap level')
    unreal.log('Flightline imported {} source textures. Geometry/material scene generation is separate.'.format(len(report)))


main()
