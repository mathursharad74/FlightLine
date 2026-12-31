#pragma once
#include "CoreMinimal.h"

class FJsonObject;

// Offline preferences only. This is not a saved solver state or a flight replay.
struct FFlightlineSessionSettings
{
 FString Mission=TEXT("dogfight");
 float FieldOfView=85;
 float WindSpeed=0,WindFrom=270,Gust=0,Turbulence=0;
 float Temperature=15,Pressure=1013.25f,Rain=0,Snow=0,Cloud=.15f,Visibility=30;
 bool IsValid(FString& Error) const;
 TSharedRef<FJsonObject> ToJson() const;
 static bool FromJson(const TSharedPtr<FJsonObject>& Json,FFlightlineSessionSettings& Out,FString& Error);
 static bool Load(const FString& Path,FFlightlineSessionSettings& Out,FString& Error);
 bool Save(const FString& Path,FString& Error) const;
 void SetWeatherPreset(int32 Preset);
};
