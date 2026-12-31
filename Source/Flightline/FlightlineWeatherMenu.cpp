#include "FlightlinePawn.h"
#include "Dom/JsonObject.h"
#include "FlightlineTerrainScenery.h"
#include "Engine/World.h"
#include "Engine/GameViewportClient.h"
#include "Widgets/SOverlay.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Input/SSpinBox.h"
#include "Widgets/Text/STextBlock.h"
#include "TimerManager.h"
#include "GameFramework/PlayerController.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "HAL/FileManager.h"
#include "Serialization/JsonSerializer.h"
#include "UnrealClient.h"

void AFlightlinePawn::WriteWeather(const TSharedRef<FJsonObject>& M){
 float GroundHeight=0;const FVector Position=GetActorLocation();
 if(TerrainScenery&&TerrainScenery->TryRenderedHeight(Position.Y/100,Position.X/100,GroundHeight))M->SetNumberField(TEXT("terrain_elevation_m"),GroundHeight);
 M->SetNumberField(TEXT("wind_speed_kts"),WindSpeedKts);M->SetNumberField(TEXT("wind_from_deg"),WindFromDegrees);
 M->SetNumberField(TEXT("gust_kts"),GustKts);M->SetNumberField(TEXT("turbulence_norm"),TurbulenceLevel);
 M->SetNumberField(TEXT("temp_c"),TemperatureC);M->SetNumberField(TEXT("qnh_hpa"),PressureHpa);
 M->SetNumberField(TEXT("rain_norm"),RainLevel);M->SetNumberField(TEXT("snow_norm"),SnowLevel);
 M->SetNumberField(TEXT("cloud_norm"),CloudLevel);M->SetNumberField(TEXT("visibility_km"),VisibilityKm);
}
void AFlightlinePawn::ToggleWeatherMenu(){
 if(VR.bRequested){bVRMenuOpen=true;VRSelection=9;ToggleMouseCapture();return;}
 if(bCreditsOpen||bMissionOpen)return;
 bWeatherMenuOpen=!bWeatherMenuOpen;
 if(bWeatherMenuOpen){bPaused=true;bLooking=false;Elevator=Aileron=Rudder=0;SetMouseReleased(true);}
 else SaveSession();
}
void AFlightlinePawn::InstallWeatherMenu(){
 auto* Viewport=GetWorld()->GetGameViewport();if(!Viewport)return;
 TSharedRef<SVerticalBox> Rows=SNew(SVerticalBox);
 Rows->AddSlot().AutoHeight().Padding(4)[SNew(STextBlock).Text(FText::FromString(TEXT("Offline weather — flight paused while editing")))];
 auto Preset=[this](int32 Kind){SetWeatherPreset(Kind);};
 TSharedRef<SHorizontalBox> Presets=SNew(SHorizontalBox);
 const TCHAR* Names[]={TEXT("Clear"),TEXT("Rain"),TEXT("Snow"),TEXT("Storm")};
 for(int32 I=0;I<4;++I)Presets->AddSlot().FillWidth(1).Padding(2)[SNew(SButton).IsFocusable(false).OnClicked_Lambda([Preset,I](){Preset(I);return FReply::Handled();})[SNew(STextBlock).Text(FText::FromString(Names[I]))]];
 Rows->AddSlot().AutoHeight()[Presets];
 auto Row=[&](const TCHAR* Label,float* Value,float Low,float High,float Delta){
  Rows->AddSlot().AutoHeight().Padding(4)[SNew(SHorizontalBox)
   +SHorizontalBox::Slot().FillWidth(1).VAlign(VAlign_Center)[SNew(STextBlock).Text(FText::FromString(Label))]
   +SHorizontalBox::Slot().AutoWidth()[SNew(SBox).WidthOverride(110)[SNew(SSpinBox<float>).MinValue(Low).MaxValue(High).MinSliderValue(Low).MaxSliderValue(High).Delta(Delta)
    .Value_Lambda([Value](){return *Value;}).OnValueChanged_Lambda([Value,Low,High](float V){if(FMath::IsFinite(V))*Value=FMath::Clamp(V,Low,High);})]]];
 };
 Row(TEXT("Wind speed (knots)"),&WindSpeedKts,0,50,1);Row(TEXT("Wind FROM (degrees true)"),&WindFromDegrees,0,359,5);
 Row(TEXT("Additional gust (knots)"),&GustKts,0,30,1);Row(TEXT("Turbulence (0–1)"),&TurbulenceLevel,0,1,.05f);
 Row(TEXT("Rain (0–1)"),&RainLevel,0,1,.05f);Row(TEXT("Snow (0–1)"),&SnowLevel,0,1,.05f);
 Row(TEXT("Cloud cover (0–1)"),&CloudLevel,0,1,.05f);Row(TEXT("Visibility (km)"),&VisibilityKm,.25f,50,.5f);
 Row(TEXT("Temperature (°C)"),&TemperatureC,-40,45,1);Row(TEXT("Sea-level pressure (hPa)"),&PressureHpa,850,1100,1);
 Rows->AddSlot().AutoHeight().Padding(4)[SNew(STextBlock).Text(FText::FromString(TEXT("Close menu, then P to fly. G gear; F flaps; Shift+F retract; B speed brake.\nFlap extension below250KIAS.\nNo internet needed. Presets are simulated conditions.")))];
 WeatherMenuWidget=SNew(SOverlay)+SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Top).Padding(16)
  [SNew(SVerticalBox)+SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Right)
   [SNew(SButton).IsFocusable(false).ContentPadding(FMargin(14,10)).OnClicked_Lambda([this](){ToggleWeatherMenu();return FReply::Handled();})[SNew(STextBlock).Text(FText::FromString(TEXT("Weather (V)")))]]
   +SVerticalBox::Slot().AutoHeight()[SNew(SBorder).Visibility_Lambda([this](){return bWeatherMenuOpen?EVisibility::Visible:EVisibility::Collapsed;}).Padding(12).BorderBackgroundColor(FLinearColor(.025f,.035f,.05f,.97f))[Rows]]];
 Viewport->AddViewportWidgetContent(WeatherMenuWidget.ToSharedRef(),101);
 if(FParse::Param(FCommandLine::Get(),TEXT("FlightlineWeatherMenuValidation"))){
  FTimerHandle OpenTimer,CaptureTimer,ExitTimer;
  GetWorld()->GetTimerManager().SetTimer(OpenTimer,[this](){if(!bWeatherMenuOpen)ToggleWeatherMenu();},5.f,false);
  GetWorld()->GetTimerManager().SetTimer(CaptureTimer,[this](){
   const FString Folder=FPaths::Combine(FPaths::ProjectSavedDir(),TEXT("Validation"));IFileManager::Get().MakeDirectory(*Folder,true);
   FScreenshotRequest::RequestScreenshot(FPaths::Combine(Folder,TEXT("weather-menu.png")),true,false);
   auto Report=MakeShared<FJsonObject>();Report->SetBoolField(TEXT("menu_open"),bWeatherMenuOpen);Report->SetBoolField(TEXT("paused"),bPaused);Report->SetBoolField(TEXT("cursor_released"),bMouseReleased);
   auto* PC=Cast<APlayerController>(GetController());Report->SetBoolField(TEXT("controller_cursor_visible"),PC&&PC->bShowMouseCursor);
   Pause();ToggleFreeLook();Report->SetBoolField(TEXT("resume_and_capture_blocked"),bPaused&&bMouseReleased&&!bLooking);
   Report->SetStringField(TEXT("scope"),TEXT("Actual packaged Slate layout and menu handlers; physical keyboard/touchpad event delivery still requires interactive review."));
   FString Text;FJsonSerializer::Serialize(Report,TJsonWriterFactory<>::Create(&Text));FFileHelper::SaveStringToFile(Text,*FPaths::Combine(Folder,TEXT("unreal-weather-menu.json")));
  },8.f,false);
  GetWorld()->GetTimerManager().SetTimer(ExitTimer,[](){FPlatformMisc::RequestExit(false);},12.f,false);
 }
}
