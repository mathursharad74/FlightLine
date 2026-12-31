using UnrealBuildTool;
using System.IO;
public class Flightline : ModuleRules {
 public Flightline(ReadOnlyTargetRules Target) : base(Target) {
  PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
  PrivateIncludePaths.Add(ModuleDirectory);
  PrivateDependencyModuleNames.AddRange(new [] {"ImageWrapper", "MeshDescription", "StaticMeshDescription", "AudioExtensions", "RenderCore", "RHI", "Slate", "SlateCore", "ProceduralMeshComponent", "HeadMountedDisplay", "XRBase"});
  PublicDependencyModuleNames.AddRange(new [] {"Core", "CoreUObject", "Engine", "InputCore", "Sockets", "Networking", "Json", "ApplicationCore"});
  if (Target.Platform == UnrealTargetPlatform.Win64) PublicSystemLibraries.Add("winmm.lib");
  RuntimeDependencies.Add(Path.GetFullPath(Path.Combine(ModuleDirectory, "../../CREDITS.txt")), StagedFileType.NonUFS);
  foreach (string Folder in new [] {"FdmRuntime", "SceneryRuntime"}) {
  string Root = Path.GetFullPath(Path.Combine(ModuleDirectory, "../../" + Folder));
  if (Directory.Exists(Root)) RuntimeDependencies.Add(Path.Combine(Root, "..."), StagedFileType.NonUFS);  }
 }
}




