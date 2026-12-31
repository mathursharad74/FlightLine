#include "FlightlineSessionSettings.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonSerializer.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "HAL/FileManager.h"
#if PLATFORM_WINDOWS
#include "Windows/WindowsHWrapper.h"
#endif

namespace
{
 struct FField {const TCHAR* Name;float FFlightlineSessionSettings::*Value;float Min,Max;};
 const FField Fields[]={
  {TEXT("field_of_view"),&FFlightlineSessionSettings::FieldOfView,40,105},
  {TEXT("wind_speed_kts"),&FFlightlineSessionSettings::WindSpeed,0,50},
  {TEXT("wind_from_deg"),&FFlightlineSessionSettings::WindFrom,0,359},
  {TEXT("gust_kts"),&FFlightlineSessionSettings::Gust,0,30},
  {TEXT("turbulence_norm"),&FFlightlineSessionSettings::Turbulence,0,1},
  {TEXT("temp_c"),&FFlightlineSessionSettings::Temperature,-40,45},
  {TEXT("qnh_hpa"),&FFlightlineSessionSettings::Pressure,850,1100},
  {TEXT("rain_norm"),&FFlightlineSessionSettings::Rain,0,1},
  {TEXT("snow_norm"),&FFlightlineSessionSettings::Snow,0,1},
  {TEXT("cloud_norm"),&FFlightlineSessionSettings::Cloud,0,1},
  {TEXT("visibility_km"),&FFlightlineSessionSettings::Visibility,.25f,50}};
}

bool FFlightlineSessionSettings::IsValid(FString& Error) const
{
 Error.Reset();
 if(Mission!=TEXT("dogfight")&&Mission!=TEXT("freeflight")&&Mission!=TEXT("runway")){Error=TEXT("Unknown mission");return false;}
 for(const auto& F:Fields){const float V=this->*(F.Value);if(!FMath::IsFinite(V)||V<F.Min||V>F.Max){Error=FString::Printf(TEXT("Invalid setting: %s"),F.Name);return false;}}
 return true;
}
TSharedRef<FJsonObject> FFlightlineSessionSettings::ToJson() const
{
 auto J=MakeShared<FJsonObject>();J->SetNumberField(TEXT("schema_version"),1);J->SetStringField(TEXT("mission"),Mission);
 for(const auto& F:Fields)J->SetNumberField(F.Name,this->*(F.Value));
 return J;
}
bool FFlightlineSessionSettings::FromJson(const TSharedPtr<FJsonObject>& J,FFlightlineSessionSettings& Out,FString& Error)
{
 Error.Reset();double Version=0;FFlightlineSessionSettings Candidate;
 if(!J.IsValid()||!J->TryGetNumberField(TEXT("schema_version"),Version)||Version!=1){Error=TEXT("Unsupported settings version");return false;}
 if(!J->TryGetStringField(TEXT("mission"),Candidate.Mission)){Error=TEXT("Missing mission");return false;}
 for(const auto& F:Fields){double V=0;if(!J->TryGetNumberField(F.Name,V)||!FMath::IsFinite(V)||V<F.Min||V>F.Max){Error=FString::Printf(TEXT("Invalid setting: %s"),F.Name);return false;}Candidate.*(F.Value)=float(V);}
 if(!Candidate.IsValid(Error))return false;
 Out=Candidate;return true;
}
bool FFlightlineSessionSettings::Load(const FString& Path,FFlightlineSessionSettings& Out,FString& Error)
{
 FString Text;
 // Bound configuration IO before allocation and parsing; no script execution or remote fields.
 const int64 Size=IFileManager::Get().FileSize(*Path);
 if(Size<0||Size>16384){Error=TEXT("Settings missing or larger than 16 KB");return false;}
 if(!FFileHelper::LoadFileToString(Text,*Path)){Error=TEXT("Cannot read settings");return false;}
 TSharedPtr<FJsonObject> J;
 if(!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text),J)){Error=TEXT("Settings JSON is damaged");return false;}
 return FromJson(J,Out,Error);
}
bool FFlightlineSessionSettings::Save(const FString& Path,FString& Error) const
{
 if(!IsValid(Error))return false;
 FString Text;FJsonSerializer::Serialize(ToJson(),TJsonWriterFactory<>::Create(&Text));
 auto& Files=IFileManager::Get();
 if(!Files.MakeDirectory(*FPaths::GetPath(Path),true)){Error=TEXT("Cannot create settings folder");return false;}
 const FString Temporary=Path+TEXT(".")+FGuid::NewGuid().ToString()+TEXT(".tmp");
 if(!FFileHelper::SaveStringToFile(Text,*Temporary,FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM)){Error=TEXT("Cannot write settings");return false;}
 // Validate the complete replacement before moving it over the accepted file.
 FFlightlineSessionSettings Verify;
 if(!Load(Temporary,Verify,Error)){Files.Delete(*Temporary);return false;}
 if(Files.FileExists(*Path)&&Files.Copy(*(Path+TEXT(".previous")),*Path,true,true)!=COPY_OK){Error=TEXT("Cannot preserve previous settings");Files.Delete(*Temporary);return false;}
#if PLATFORM_WINDOWS
 // IFileManager::Move deletes an existing destination first. Use same-volume
 // Windows replacement instead so an interrupted write cannot leave a gap.
 const bool Replaced=!!::MoveFileExW(*FPaths::ConvertRelativePathToFull(Temporary),*FPaths::ConvertRelativePathToFull(Path),MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH);
#else
 const bool Replaced=Files.Move(*Path,*Temporary,true,false,false,true);
#endif
 if(!Replaced){Error=TEXT("Cannot replace settings");Files.Delete(*Temporary);return false;}
 return true;
}
void FFlightlineSessionSettings::SetWeatherPreset(int32 Kind)
{
 WindSpeed=Gust=Turbulence=Rain=Snow=0;WindFrom=270;Temperature=15;Pressure=1013.25f;Cloud=.15f;Visibility=30;
 if(Kind==1){WindSpeed=12;Gust=4;Turbulence=.2f;Rain=.65f;Cloud=.85f;Visibility=4;Temperature=12;}
 if(Kind==2){WindSpeed=10;Gust=3;Turbulence=.15f;Snow=.7f;Cloud=.9f;Visibility=2;Temperature=-5;}
 if(Kind==3){WindSpeed=25;Gust=15;Turbulence=.65f;Rain=1;Cloud=1;Visibility=1;Temperature=18;}
}
