using UnrealBuildTool;
using System.Collections.Generic;
public class FlightlineEditorTarget : TargetRules {
 public FlightlineEditorTarget(TargetInfo Target) : base(Target) {
  Type = TargetType.Editor; DefaultBuildSettings = BuildSettingsVersion.V7;
  ExtraModuleNames.Add("Flightline");
 }
}

