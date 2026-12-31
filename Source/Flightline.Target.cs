using UnrealBuildTool;
using System.Collections.Generic;
public class FlightlineTarget : TargetRules {
 public FlightlineTarget(TargetInfo Target) : base(Target) {
  Type = TargetType.Game; DefaultBuildSettings = BuildSettingsVersion.V7;
  ExtraModuleNames.Add("Flightline");
 }
}

