from pathlib import Path
r=Path(__file__).resolve().parents[1];p=r/'Source/Flightline/FlightlineMissionMenu.cpp';s=p.read_text(encoding='utf-8-sig');s=s.replace('#include "Widgets/Input/SComboBox.h"','#include "Widgets/Input/SComboBox.h"\n#include "Widgets/Input/SSearchBox.h"')
pos=s.index('void AFlightlinePawn::InstallMissionMenu()')
s=s[:pos]+'''void AFlightlinePawn::FilterCityChoices(const FString& Query)
{
 TArray<FString> Terms;Query.ParseIntoArrayWS(Terms);FilteredCityChoices.Reset();
 for(const auto& Choice:CityChoices){bool Match=true;for(const auto& Term:Terms)if(!Choice->Search.Contains(Term,ESearchCase::IgnoreCase)){Match=false;break;}if(Match)FilteredCityChoices.Add(Choice);}
 if(!FilteredCityChoices.Contains(SelectedCityChoice))SelectedCityChoice=FilteredCityChoices.Num()?FilteredCityChoices[0]:nullptr;
 if(CityCombo.IsValid()){CityCombo->RefreshOptions();CityCombo->SetSelectedItem(SelectedCityChoice);}
}
''' +s[pos:]
s=s.replace('Option->Label=City.Jurisdiction+TEXT(" / ")+City.Name;CityChoices.Add(Option);','Option->Label=City.Jurisdiction+TEXT(" / ")+City.Name;Option->Search=Option->Label+TEXT(" ")+City.Ascii;CityChoices.Add(Option);')
s=s.replace('if(CityChoices.Num()){SelectedCityChoice=CityChoices[0];','FilteredCityChoices=CityChoices;if(CityChoices.Num()){SelectedCityChoice=CityChoices[0];')
s=s.replace('TEXT("Explore a city")','TEXT("Explore a city or town")').replace('TEXT("Choose a city")','TEXT("No matching town")')
s=s.replace('Rows->AddSlot().AutoHeight()[SNew(SComboBox<TSharedPtr<FFlightlineCityChoice>>).OptionsSource(&CityChoices)', 'Rows->AddSlot().AutoHeight().Padding(0,0,0,5)[SNew(SSearchBox).HintText(FText::FromString(TEXT("Search town and state/province, e.g. MA Lexington"))).OnTextChanged_Lambda([this](const FText& Text){FilterCityChoices(Text.ToString());})];Rows->AddSlot().AutoHeight()[SAssignNew(CityCombo,SComboBox<TSharedPtr<FFlightlineCityChoice>>).OptionsSource(&FilteredCityChoices)')
s=s.replace('TEXT("Prepare city flight — then P to fly")','TEXT("Prepare town/city flight — then P to fly")')
s=s.replace('Explore major cities across MA, NY, VT, CT, RI, NH and Quebec.','Explore mapped towns and cities across MA, NY, VT, CT, RI, NH and Quebec.')
p.write_text(s,encoding='utf-8')
p=r/'Source/Flightline/FlightlineVR.cpp';s=p.read_text(encoding='utf-8-sig');s=s.replace('TEXT("City: %s (left/right)")','TEXT("Town/city: %s (left/right)")').replace('?*CityScenery->Catalogue()[VRSelectedCity].Name:', '?*(CityScenery->Catalogue()[VRSelectedCity].Jurisdiction+TEXT(" / ")+CityScenery->Catalogue()[VRSelectedCity].Name):');p.write_text(s,encoding='utf-8')
