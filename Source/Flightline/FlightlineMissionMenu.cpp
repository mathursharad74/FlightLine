#include "FlightlinePawn.h"
#include "FlightlineDogfight.h"
#include "FlightlineCityScenery.h"
#include "FlightlineGeodesy.h"
#include "Widgets/Input/SComboBox.h"
#include "Widgets/Input/SSearchBox.h"
#include "Camera/CameraComponent.h"
#include "Engine/World.h"
#include "Engine/GameViewportClient.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "HAL/FileManager.h"
#include "Styling/CoreStyle.h"
#include "Widgets/SOverlay.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Text/STextBlock.h"
#include "TimerManager.h"
#include "UnrealClient.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonSerializer.h"

FFlightlineSessionSettings AFlightlinePawn::CaptureSession() const
{
 FFlightlineSessionSettings S;S.Mission=SelectedMission;S.FieldOfView=VR.bRequested?VRDesktopFOV:Camera->FieldOfView;
 S.WindSpeed=WindSpeedKts;S.WindFrom=WindFromDegrees;S.Gust=GustKts;S.Turbulence=TurbulenceLevel;
 S.Temperature=TemperatureC;S.Pressure=PressureHpa;S.Rain=RainLevel;S.Snow=SnowLevel;S.Cloud=CloudLevel;S.Visibility=VisibilityKm;return S;
}
void AFlightlinePawn::ApplySession(const FFlightlineSessionSettings& S)
{
 FString Error;if(!S.IsValid(Error)){SessionStatus=Error;return;}
 SelectedMission=S.Mission;Camera->SetFieldOfView(S.FieldOfView);
 WindSpeedKts=S.WindSpeed;WindFromDegrees=S.WindFrom;GustKts=S.Gust;TurbulenceLevel=S.Turbulence;
 TemperatureC=S.Temperature;PressureHpa=S.Pressure;RainLevel=S.Rain;SnowLevel=S.Snow;CloudLevel=S.Cloud;VisibilityKm=S.Visibility;
}
void AFlightlinePawn::SaveSession()
{
 if(!bPersistSession)return;
 FString Error;
 const bool Saved=CaptureSession().Save(FPaths::ProjectSavedDir()/TEXT("Flightline/session-v1.json"),Error);
 if(Saved)bSessionAutoSave=true;
 SessionStatus=Saved?TEXT("Mission, weather and view saved on this PC."):Error;
}
void AFlightlinePawn::LoadSession()
{
 if(!bPersistSession)return;
 const FString Path=FPaths::ProjectSavedDir()/TEXT("Flightline/session-v1.json");
 if(!FPaths::FileExists(Path)){SessionStatus=TEXT("Choose a mission. All conditions run offline.");return;}
 FFlightlineSessionSettings S;FString Error;
 if(FFlightlineSessionSettings::Load(Path,S,Error)){ApplySession(S);SessionStatus=TEXT("Saved mission, weather and view restored.");}
 else {bSessionAutoSave=false;SessionStatus=Error+TEXT(". Using defaults; the damaged file is unchanged until you save a new mission.");}
}
void AFlightlinePawn::SetWeatherPreset(int32 Kind)
{
 auto S=CaptureSession();S.SetWeatherPreset(Kind);ApplySession(S);
}
void AFlightlinePawn::ToggleMissionMenu()
{
 if(VR.bRequested){ToggleVRMenu();return;}
 bMissionOpen=!bMissionOpen;
 if(bMissionOpen){bWeatherMenuOpen=false;bCreditsOpen=false;ToggleMouseCapture();}
}
void AFlightlinePawn::OpenCityMenu(){bPaused=true;bJoystickThrottleArmed=false;if(VR.bRequested){bVRMenuOpen=true;VRSelection=26;bMissionOpen=false;}else {bMissionOpen=!bMissionOpen;bWeatherMenuOpen=bCreditsOpen=false;}ToggleMouseCapture();}
void AFlightlinePawn::TravelToCity(int32 Id){if(!CityScenery)return;UFlightlineCityScenery::FCity C;if(!CityScenery->FindCity(Id,C))return;CityStartId=Id;SelectedMission=TEXT("freeflight");const float Fov=Camera->FieldOfView;ResetAircraft(false);Camera->SetFieldOfView(Fov);bMissionOpen=false;bVRMenuOpen=false;bPaused=true;ToggleMouseCapture();}
void AFlightlinePawn::PrepareMission()
{
 const float Fov=Camera->FieldOfView;CityStartId=0;RegionalStartIndex=0;
 ResetAircraft(SelectedMission==TEXT("runway"));
 Camera->SetFieldOfView(Fov);
 if(SelectedMission==TEXT("dogfight")&&Dogfight)Dogfight->Arm();
 bMissionOpen=false;ToggleMouseCapture();SaveSession();
}
void AFlightlinePawn::FilterCityChoices(const FString& Query)
{
 TArray<FString> Terms;Query.ParseIntoArrayWS(Terms);FilteredCityChoices.Reset();
 for(const auto& Choice:CityChoices){bool Match=true;for(const auto& Term:Terms){const FString Code=Term.ToUpper();const bool IsCode=Code==TEXT("MA")||Code==TEXT("NY")||Code==TEXT("VT")||Code==TEXT("CT")||Code==TEXT("RI")||Code==TEXT("NH")||Code==TEXT("QC")||Code==TEXT("ON")||Code==TEXT("MI");if(!(IsCode?Choice->Label.StartsWith(Code+TEXT(" / ")):Choice->Search.Contains(Term,ESearchCase::IgnoreCase))){Match=false;break;}}if(Match)FilteredCityChoices.Add(Choice);}
 TArray<FString> NameTerms;for(const auto& Term:Terms){const FString Code=Term.ToUpper();if(Code!=TEXT("MA")&&Code!=TEXT("NY")&&Code!=TEXT("VT")&&Code!=TEXT("CT")&&Code!=TEXT("RI")&&Code!=TEXT("NH")&&Code!=TEXT("QC")&&Code!=TEXT("ON")&&Code!=TEXT("MI"))NameTerms.Add(Term);}const FString NameQuery=FString::Join(NameTerms,TEXT(" "));
 auto Exact=[&](const TSharedPtr<FFlightlineCityChoice>& Choice){const FString Name=Choice->Label.Mid(5);return !NameQuery.IsEmpty()&&(Name.Equals(NameQuery,ESearchCase::IgnoreCase)||Name.StartsWith(NameQuery+TEXT(" ("),ESearchCase::IgnoreCase));};
 FilteredCityChoices.StableSort([&](const TSharedPtr<FFlightlineCityChoice>& A,const TSharedPtr<FFlightlineCityChoice>& B){const bool EA=Exact(A),EB=Exact(B);return EA!=EB?EA:A->Label<B->Label;});
 if(FilteredCityChoices.Num()&&Exact(FilteredCityChoices[0]))SelectedCityChoice=FilteredCityChoices[0];else if(!FilteredCityChoices.Contains(SelectedCityChoice))SelectedCityChoice=FilteredCityChoices.Num()?FilteredCityChoices[0]:nullptr;
 if(CityCombo.IsValid()){CityCombo->RefreshOptions();CityCombo->SetSelectedItem(SelectedCityChoice);}
}
void AFlightlinePawn::InstallMissionMenu()
{
 auto* Viewport=GetWorld()->GetGameViewport();if(!Viewport)return;
 auto Rows=SNew(SVerticalBox);
 Rows->AddSlot().AutoHeight().Padding(0,0,0,12)[SNew(STextBlock).Font(FCoreStyle::GetDefaultFontStyle("Bold",24)).Text(FText::FromString(TEXT("FLIGHTLINE")))];
 Rows->AddSlot().AutoHeight().Padding(0,0,0,12)[SNew(STextBlock).AutoWrapText(true).Text(FText::FromString(TEXT("F-16 flight and guns-only combat. Choose a sortie, prepare it, then press Fly or P. Flight stays paused until you are ready.")))];
 auto Mission=[&](const TCHAR* Id,const TCHAR* Title,const TCHAR* Brief){
  const FString Key(Id);
  Rows->AddSlot().AutoHeight().Padding(0,3)[SNew(SButton).IsFocusable(false).ContentPadding(FMargin(12,9))
   .OnClicked_Lambda([this,Key](){SelectedMission=Key;return FReply::Handled();})
   [SNew(SVerticalBox)+SVerticalBox::Slot().AutoHeight()[SNew(STextBlock).Font(FCoreStyle::GetDefaultFontStyle("Bold",14)).Text_Lambda([this,Key,Title](){return FText::FromString((SelectedMission==Key?TEXT("[Selected]  "):TEXT(""))+FString(Title));})]
    +SVerticalBox::Slot().AutoHeight().Padding(0,3)[SNew(STextBlock).AutoWrapText(true).Text(FText::FromString(Brief))]]];
 };
 Mission(TEXT("dogfight"),TEXT("Guns-only intercept"),TEXT("One nearby F-16 on radar. Tab locks; Ctrl or joystick trigger fires. Follow the lead cue. No missiles."));
 Mission(TEXT("freeflight"),TEXT("Boston free flight"),TEXT("Airborne over Logan with no opponent. Explore the harbor, city and installed Massachusetts terrain."));
 Mission(TEXT("runway"),TEXT("Logan runway practice"),TEXT("Start on the runway, gear down and engine running. W/S power, Space brakes, G gear, B speed brake."));
 if(CityScenery){TMap<FString,int32> NameCounts;for(const auto& City:CityScenery->Catalogue())++NameCounts.FindOrAdd(City.Jurisdiction+TEXT(" / ")+City.Name);for(const auto& City:CityScenery->Catalogue()){auto Option=MakeShared<FFlightlineCityChoice>();Option->Id=City.Id;Option->Label=City.Jurisdiction+TEXT(" / ")+City.Name;if(NameCounts[Option->Label]>1){double Lat,Lon;if(FlightlineGeo::Unproject(City.E,City.N,Lat,Lon))Option->Label+=FString::Printf(TEXT(" (%.2f, %.2f)"),Lat,Lon);}if(City.MappedParts==0)Option->Label+=TEXT(" (limited map detail)");Option->Search=Option->Label+TEXT(" ")+City.Ascii;CityChoices.Add(Option);}CityChoices.Sort([](const TSharedPtr<FFlightlineCityChoice>& A,const TSharedPtr<FFlightlineCityChoice>& B){return A->Label<B->Label;});FilteredCityChoices=CityChoices;if(CityChoices.Num()){SelectedCityChoice=CityChoices[0];Rows->AddSlot().AutoHeight().Padding(0,12,0,4)[SNew(STextBlock).Font(FCoreStyle::GetDefaultFontStyle("Bold",14)).Text(FText::FromString(TEXT("Explore a town, city or airport")))];Rows->AddSlot().AutoHeight().Padding(0,0,0,5)[SNew(SSearchBox).HintText(FText::FromString(TEXT("Search place, state/province or airport, e.g. MI Detroit / CYYZ"))).OnTextChanged_Lambda([this](const FText& Text){FilterCityChoices(Text.ToString());})];Rows->AddSlot().AutoHeight()[SAssignNew(CityCombo,SComboBox<TSharedPtr<FFlightlineCityChoice>>).OptionsSource(&FilteredCityChoices).InitiallySelectedItem(SelectedCityChoice).OnGenerateWidget_Lambda([](TSharedPtr<FFlightlineCityChoice> Choice){return SNew(STextBlock).Text(FText::FromString(Choice->Label));}).OnSelectionChanged_Lambda([this](TSharedPtr<FFlightlineCityChoice> Choice,ESelectInfo::Type){SelectedCityChoice=Choice;})[SNew(STextBlock).Text_Lambda([this](){return FText::FromString(SelectedCityChoice.IsValid()?SelectedCityChoice->Label:TEXT("No matching town"));})]];Rows->AddSlot().AutoHeight().Padding(0,5)[SNew(SButton).IsFocusable(false).ContentPadding(10).OnClicked_Lambda([this](){if(SelectedCityChoice.IsValid())TravelToCity(SelectedCityChoice->Id);return FReply::Handled();})[SNew(STextBlock).Text(FText::FromString(TEXT("Prepare location flight — then P to fly")))]];}}
 Rows->AddSlot().AutoHeight().Padding(0,12,0,3)[SNew(STextBlock).Text(FText::FromString(TEXT("Offline weather"))).Font(FCoreStyle::GetDefaultFontStyle("Bold",14))];
 auto Presets=SNew(SHorizontalBox);const TCHAR* Names[]={TEXT("Clear"),TEXT("Rain"),TEXT("Snow"),TEXT("Storm")};
 for(int32 I=0;I<4;++I)Presets->AddSlot().FillWidth(1).Padding(2)[SNew(SButton).IsFocusable(false).ContentPadding(FMargin(8,8)).OnClicked_Lambda([this,I](){SetWeatherPreset(I);return FReply::Handled();})[SNew(STextBlock).Text(FText::FromString(Names[I]))]];
 Rows->AddSlot().AutoHeight()[Presets];
 Rows->AddSlot().AutoHeight().Padding(0,5)[SNew(STextBlock).AutoWrapText(true).Text_Lambda([this](){return FText::FromString(FString::Printf(TEXT("Wind %.0f kt from %.0f true / gust +%.0f / turbulence %.2f\nRain %.0f%% / snow %.0f%% / visibility %.1f km"),WindSpeedKts,WindFromDegrees,GustKts,TurbulenceLevel,RainLevel*100,SnowLevel*100,VisibilityKm));})];
 Rows->AddSlot().AutoHeight().Padding(0,8)[SNew(STextBlock).AutoWrapText(true).Text(FText::FromString(TEXT("Look: M toggles mouse/touchpad look; I/J/K/L turn your head. Q/A zoom; C centers. Esc releases the mouse and pauses. V opens detailed weather. F2 reopens this menu.")))];
 Rows->AddSlot().AutoHeight().Padding(0,5)[SNew(STextBlock).AutoWrapText(true).ColorAndOpacity(FLinearColor(.72f,.8f,.88f)).Text(FText::FromString(TEXT("Explore mapped towns and cities across MA, NY, VT, CT, RI, NH, MI, Quebec and Ontario. F3 searches locations and airport codes. F4 toggles airport locator assistance; real runway lighting follows source data.")))];
 Rows->AddSlot().AutoHeight().Padding(0,5)[SNew(STextBlock).AutoWrapText(true).Text_Lambda([this](){return FText::FromString(SessionStatus);})];
 Rows->AddSlot().AutoHeight().Padding(0,12,0,0)[SNew(SHorizontalBox)
  +SHorizontalBox::Slot().FillWidth(1)[SNew(SButton).IsFocusable(false).ContentPadding(FMargin(14,10)).OnClicked_Lambda([this](){PrepareMission();return FReply::Handled();})[SNew(STextBlock).Text(FText::FromString(TEXT("Prepare selected mission")))]]
  +SHorizontalBox::Slot().AutoWidth().Padding(8,0)[SNew(SButton).IsFocusable(false).ContentPadding(FMargin(14,10)).OnClicked_Lambda([this](){ToggleMissionMenu();return FReply::Handled();})[SNew(STextBlock).Text(FText::FromString(TEXT("Close")))]]
  +SHorizontalBox::Slot().AutoWidth()[SNew(SButton).IsFocusable(false).ContentPadding(FMargin(14,10)).OnClicked_Lambda([this](){ExitGame();return FReply::Handled();})[SNew(STextBlock).Text(FText::FromString(TEXT("Exit")))]]];
 MissionWidget=SNew(SOverlay).Visibility_Lambda([this](){return bMissionOpen?EVisibility::Visible:EVisibility::Collapsed;})
  +SOverlay::Slot()[SNew(SBorder).BorderBackgroundColor(FLinearColor(0,0,0,.7f))]
  +SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center)[SNew(SBox).WidthOverride(700).MaxDesiredHeight(830)[SNew(SBorder).Padding(22).BorderBackgroundColor(FLinearColor(.018f,.035f,.055f,.99f))[SNew(SScrollBox)+SScrollBox::Slot()[Rows]]]];
 Viewport->AddViewportWidgetContent(MissionWidget.ToSharedRef(),109);
 // City travel fixture uses the same paused menu/reset path as the player.
 if(FParse::Param(FCommandLine::Get(),TEXT("FlightlineCityMenuValidation"))||FParse::Param(FCommandLine::Get(),TEXT("FlightlineTownMenuValidation"))){
  auto Report=MakeShared<FJsonObject>();FTimerHandle Open,Capture,Travel,Finish;
  GetWorld()->GetTimerManager().SetTimer(Open,[this,Report](){OpenCityMenu();Report->SetBoolField(TEXT("city_menu_paused_released"),bMissionOpen&&bPaused&&bMouseReleased);Report->SetNumberField(TEXT("city_choices"),CityChoices.Num());FString AirportQuery;if(FParse::Value(FCommandLine::Get(),TEXT("FlightlineAirportMenu="),AirportQuery)){FilterCityChoices(AirportQuery);UFlightlineCityScenery::FCity Airport;Report->SetBoolField(TEXT("airport_search_matched"),CityScenery->FindCity(AirportQuery,Airport)&&SelectedCityChoice.IsValid()&&SelectedCityChoice->Id==Airport.Id);}if(FParse::Param(FCommandLine::Get(),TEXT("FlightlineTownMenuValidation"))){FilterCityChoices(TEXT("MA Lexington"));Report->SetNumberField(TEXT("filtered_choices"),FilteredCityChoices.Num());Report->SetBoolField(TEXT("search_matched_town"),SelectedCityChoice.IsValid()&&SelectedCityChoice->Label==TEXT("MA / Lexington"));}},5,false);
  GetWorld()->GetTimerManager().SetTimer(Capture,[this](){const FString Dir=FPaths::ProjectSavedDir()/TEXT("Validation");IFileManager::Get().MakeDirectory(*Dir,true);FScreenshotRequest::RequestScreenshot(Dir/TEXT("city-menu.png"),true,false);},7,false);
  GetWorld()->GetTimerManager().SetTimer(Travel,[this,Report](){UFlightlineCityScenery::FCity C;if(CityScenery&&((FParse::Param(FCommandLine::Get(),TEXT("FlightlineTownMenuValidation"))||Report->HasField(TEXT("airport_search_matched")))?(SelectedCityChoice.IsValid()&&CityScenery->FindCity(SelectedCityChoice->Id,C)):CityScenery->FindCity(TEXT("Montreal"),C))){TravelToCity(C.Id);Report->SetNumberField(TEXT("selected_city_id"),C.Id);Report->SetBoolField(TEXT("safe_city_prepare"),bPaused&&!bMissionOpen&&!bJoystickThrottleArmed&&bGunTriggerBlocked&&bMouseReleased);}},9,false);
  GetWorld()->GetTimerManager().SetTimer(Finish,[this,Report](){Report->SetBoolField(TEXT("solver_acknowledged"),bReady&&!PendingReset.IsValid());Report->SetBoolField(TEXT("remains_paused"),bPaused);const bool Passed=(!Report->HasField(TEXT("airport_search_matched"))||Report->GetBoolField(TEXT("airport_search_matched")))&&Report->GetBoolField(TEXT("city_menu_paused_released"))&&Report->GetNumberField(TEXT("city_choices"))==CityScenery->Catalogue().Num()&&(!FParse::Param(FCommandLine::Get(),TEXT("FlightlineTownMenuValidation"))||(Report->GetNumberField(TEXT("city_choices"))>=16095&&Report->GetBoolField(TEXT("search_matched_town"))))&&Report->HasField(TEXT("safe_city_prepare"))&&Report->GetBoolField(TEXT("safe_city_prepare"))&&bReady&&!PendingReset.IsValid()&&bPaused;Report->SetBoolField(TEXT("passed"),Passed);Report->SetStringField(TEXT("scope"),TEXT("Normal desktop menu/reset handlers and real portable solver, synthetic selection; not physical joystick/headset input"));const FString Dir=FPaths::ProjectSavedDir()/TEXT("Validation");IFileManager::Get().MakeDirectory(*Dir,true);FString Text;FJsonSerializer::Serialize(Report,TJsonWriterFactory<>::Create(&Text));FFileHelper::SaveStringToFile(Text,*(Dir/TEXT("city-menu.json")));FPlatformMisc::RequestExitWithStatus(false,Passed?0:2);},24,false);
 }
 // Packaged integration fixture invokes normal mission/menu handlers, never writes flight pose.
 if(FParse::Param(FCommandLine::Get(),TEXT("FlightlineMissionValidation"))){
  auto Report=MakeShared<FJsonObject>();
  FTimerHandle Open,Capture,Prepare,Finish;
  GetWorld()->GetTimerManager().SetTimer(Open,[this,Report](){ToggleMissionMenu();Pause();ToggleFreeLook();Report->SetBoolField(TEXT("menu_blocks_resume_and_capture"),bMissionOpen&&bPaused&&bMouseReleased&&!bLooking);},5,false);
  GetWorld()->GetTimerManager().SetTimer(Capture,[this](){const FString Dir=FPaths::ProjectSavedDir()/TEXT("Validation");IFileManager::Get().MakeDirectory(*Dir,true);FScreenshotRequest::RequestScreenshot(Dir/TEXT("mission-menu.png"),true,false);},7,false);
  GetWorld()->GetTimerManager().SetTimer(Prepare,[this,Report](){SelectedMission=TEXT("freeflight");SetWeatherPreset(1);PrepareMission();Report->SetBoolField(TEXT("prepared_paused_freeflight"),bPaused&&!bMissionOpen&&bMouseReleased&&Dogfight&&!Dogfight->IsActive());Report->SetBoolField(TEXT("rain_preset_applied"),RainLevel==.65f&&WindSpeedKts==12);},8,false);
  GetWorld()->GetTimerManager().SetTimer(Finish,[this,Report](){
   Report->SetBoolField(TEXT("solver_acknowledged"),bReady&&!PendingReset.IsValid());
   const bool Passed=Report->GetBoolField(TEXT("menu_blocks_resume_and_capture"))&&Report->GetBoolField(TEXT("prepared_paused_freeflight"))&&Report->GetBoolField(TEXT("rain_preset_applied"))&&bReady&&bPaused;
   Report->SetBoolField(TEXT("passed"),Passed);Report->SetStringField(TEXT("input_method"),TEXT("Normal C++ menu handlers; synthetic, not physical mouse input"));
   FString Text;FJsonSerializer::Serialize(Report,TJsonWriterFactory<>::Create(&Text));const FString Dir=FPaths::ProjectSavedDir()/TEXT("Validation");IFileManager::Get().MakeDirectory(*Dir,true);FFileHelper::SaveStringToFile(Text,*(Dir/TEXT("unreal-mission-menu.json")));FPlatformMisc::RequestExitWithStatus(false,Passed?0:2);
  },13,false);
 }
}
