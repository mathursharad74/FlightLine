#include "FlightlinePawn.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "TimerManager.h"
#include "UnrealClient.h"
#include "HAL/FileManager.h"
#include "Styling/CoreStyle.h"
#include "Widgets/SOverlay.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Text/STextBlock.h"

void AFlightlinePawn::ToggleCredits(){
 if(VR.bRequested){bVRMenuOpen=true;ToggleMouseCapture();return;}
 bCreditsOpen=!bCreditsOpen;
 if(bCreditsOpen){
  bWeatherMenuOpen=false;bMissionOpen=false;
  ToggleMouseCapture();
 }
}

void AFlightlinePawn::InstallCredits(){
 auto* Viewport=GetWorld()->GetGameViewport();if(!Viewport)return;
 FString Credits;
 const bool Loaded=FFileHelper::LoadFileToString(Credits,*(FPaths::ProjectDir()/TEXT("CREDITS.txt")));
 if(!Loaded)Credits=TEXT("See CREDITS.txt next to Flightline.exe.");
 CreditsWidget=SNew(SOverlay).Visibility_Lambda([this](){return bCreditsOpen?EVisibility::Visible:EVisibility::Collapsed;})
  +SOverlay::Slot()[SNew(SBorder).BorderBackgroundColor(FLinearColor(0,0,0,.7f))]
  +SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center)
  [SNew(SBox).WidthOverride(640).MaxDesiredHeight(460)
   [SNew(SBorder).Padding(24).BorderBackgroundColor(FLinearColor(.028f,.045f,.06f,1))
    [SNew(SVerticalBox)
     +SVerticalBox::Slot().AutoHeight().Padding(0,0,0,14)
      [SNew(STextBlock).Text(FText::FromString(TEXT("FLIGHTLINE  /  CREDITS"))).Font(FCoreStyle::GetDefaultFontStyle("Bold",18))]
     +SVerticalBox::Slot().FillHeight(1)
      [SNew(SScrollBox)+SScrollBox::Slot()[SNew(STextBlock).Text(FText::FromString(Credits)).AutoWrapText(true)]]
     +SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Right).Padding(0,14,0,0)
      [SNew(SButton).IsFocusable(false).ContentPadding(FMargin(16,8)).OnClicked_Lambda([this](){ToggleCredits();return FReply::Handled();})
       [SNew(STextBlock).Text(FText::FromString(TEXT("Close")))]]
    ]
   ]
  ];
 Viewport->AddViewportWidgetContent(CreditsWidget.ToSharedRef(),110);
 if(FParse::Param(FCommandLine::Get(),TEXT("FlightlineCreditsValidation"))){
  FTimerHandle Open,Capture,Exit;
  GetWorld()->GetTimerManager().SetTimer(Open,[this](){ToggleCredits();},4,false);
  GetWorld()->GetTimerManager().SetTimer(Capture,[this,Loaded](){
   const FString Folder=FPaths::ProjectSavedDir()/TEXT("Validation");IFileManager::Get().MakeDirectory(*Folder,true);
   FScreenshotRequest::RequestScreenshot(Folder/TEXT("credits.png"),true,false);
   const bool Passed=Loaded&&bCreditsOpen&&bPaused&&bMouseReleased&&!bLooking;
   FFileHelper::SaveStringToFile(Passed?TEXT("PASS"):TEXT("FAIL"),*(Folder/TEXT("credits-state.txt")));
  },6,false);
  GetWorld()->GetTimerManager().SetTimer(Exit,[](){FPlatformMisc::RequestExit(false);},8,false);
 }
}
