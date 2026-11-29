// Hollowlight - title and pause menus (see header)

#include "HollowMenu.h"
#include "HollowStealth.h"
#include "GameMapsSettings.h"
#include "HollowUI.h"
#include "HollowIntro.h"
#include "AudioDevice.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/Button.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Components/HorizontalBox.h"
#include "Components/HorizontalBoxSlot.h"
#include "Components/Image.h"
#include "Components/AudioComponent.h"
#include "Sound/SoundBase.h"
#include "Components/Overlay.h"
#include "Components/OverlaySlot.h"
#include "Components/SizeBox.h"
#include "Engine/FontFace.h"
#include "Engine/Texture2D.h"
#include "Fonts/CompositeFont.h"
#include "Engine/Engine.h"
#include "GameFramework/Character.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/GameUserSettings.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Engine/GameViewportClient.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Text/STextBlock.h"
#include "Widgets/Layout/SBox.h"
#include "RHI.h"
#include "Engine/PostProcessVolume.h"
#include "EngineUtils.h"

namespace
{
	const FLinearColor Pale(0.78f, 0.82f, 0.9f);
	const FLinearColor Dim(0.45f, 0.48f, 0.55f);
	const FLinearColor Scarf(0.95f, 0.16f, 0.12f);
	const TCHAR* ConfigSection = TEXT("/Script/Hollowlight.Settings");

	const FLinearColor Bright(0.97f, 0.97f, 1.0f);

	UTextBlock* NewText(UWidgetTree* Tree, const FText& Text, int32 Size, int32 Spacing, const FLinearColor& Color, bool bBold = false)
	{
		UTextBlock* T = Tree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass());
		T->SetText(Text);
		T->SetFont(HollowUI::Serif(Size, bBold, Spacing));
		T->SetColorAndOpacity(FSlateColor(Color));
		T->SetShadowOffset(FVector2D(1.0f, 2.0f));
		T->SetShadowColorAndOpacity(FLinearColor(0.0f, 0.0f, 0.02f, 0.7f));
		return T;
	}

	UImage* NewImage(UWidgetTree* Tree, const TCHAR* Path, const FVector2D& Size) { return HollowUI::NewImage(Tree, Path, Size); }

	/** a thin red line (for "-- Demo --") */
	USizeBox* NewLine(UWidgetTree* Tree, float Width)
	{
		USizeBox* S = Tree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
		S->SetWidthOverride(Width);
		S->SetHeightOverride(2.0f);
		UBorder* L = Tree->ConstructWidget<UBorder>(UBorder::StaticClass());
		L->SetBrushColor(FLinearColor(0.75f, 0.06f, 0.06f, 0.9f));
		S->SetContent(L);
		return S;
	}

	FText QualityName(int32 Level)
	{
		switch (Level)
		{
		case 0: return NSLOCTEXT("Hollowlight", "QLow", "Low");
		case 1: return NSLOCTEXT("Hollowlight", "QMed", "Medium");
		case 2: return NSLOCTEXT("Hollowlight", "QHigh", "High");
		default: return NSLOCTEXT("Hollowlight", "QEpic", "Epic");
		}
	}

	FText WindowName(EWindowMode::Type Mode)
	{
		switch (Mode)
		{
		case EWindowMode::Fullscreen: return NSLOCTEXT("Hollowlight", "WFull", "Fullscreen");
		case EWindowMode::WindowedFullscreen: return NSLOCTEXT("Hollowlight", "WBorderless", "Borderless");
		default: return NSLOCTEXT("Hollowlight", "WWin", "Windowed");
		}
	}
}

// ---------------------------------------------------------------- widget

UButton* UHollowMenuWidget::AddButton(UVerticalBox* Box, const FText& Label, UTextBlock*& OutText)
{
	UButton* B = WidgetTree->ConstructWidget<UButton>(UButton::StaticClass());
	FButtonStyle Style = B->GetStyle();
	for (FSlateBrush* Brush : {&Style.Normal, &Style.Hovered, &Style.Pressed})
	{
		Brush->DrawAs = ESlateBrushDrawType::NoDrawType;
	}
	Style.NormalPadding = FMargin(0.0f);
	Style.PressedPadding = FMargin(0.0f);
	B->SetStyle(Style);

	// [ red brush stroke (when selected) ]  behind  [ the label ]
	USizeBox* Size = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	Size->SetMinDesiredWidth(330.0f);
	Size->SetHeightOverride(60.0f);
	UOverlay* Over = WidgetTree->ConstructWidget<UOverlay>(UOverlay::StaticClass());
	Size->SetContent(Over);
	UImage* Stroke = NewImage(WidgetTree, TEXT("/Game/UI/T_BrushStroke.T_BrushStroke"), FVector2D(330.0f, 60.0f));
	Stroke->SetRenderOpacity(0.0f);
	UOverlaySlot* StrokeSlot = Over->AddChildToOverlay(Stroke);
	StrokeSlot->SetHorizontalAlignment(HAlign_Fill);
	StrokeSlot->SetVerticalAlignment(VAlign_Fill);
	OutText = NewText(WidgetTree, Label, 30, 40, Pale);
	UOverlaySlot* TextSlot = Over->AddChildToOverlay(OutText);
	TextSlot->SetVerticalAlignment(VAlign_Center);
	TextSlot->SetPadding(FMargin(110.0f, 0.0f, 60.0f, 2.0f));
	B->SetContent(Size);

	UVerticalBoxSlot* S = Box->AddChildToVerticalBox(B);
	S->SetHorizontalAlignment(HAlign_Left);
	S->SetPadding(FMargin(0.0f, 1.0f));
	Buttons.Add(B);
	Labels.Add(OutText);
	Strokes.Add(Stroke);
	StrokeAlpha.Add(0.0f);
	return B;
}

void UHollowMenuWidget::AddKeyCap(UHorizontalBox* Row, const FText& Key)
{
	UBorder* Cap = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass());
	FSlateBrush Brush;
	Brush.DrawAs = ESlateBrushDrawType::RoundedBox;
	Brush.TintColor = FSlateColor(FLinearColor(0.02f, 0.03f, 0.06f, 0.55f));
	Brush.OutlineSettings = FSlateBrushOutlineSettings(FVector4(3.0f, 3.0f, 3.0f, 3.0f), FSlateColor(FLinearColor(0.8f, 0.84f, 0.92f, 0.9f)), 1.5f);
	Cap->SetBrush(Brush);
	Cap->SetPadding(FMargin(7.0f, 1.0f, 7.0f, 2.0f));
	Cap->SetContent(NewText(WidgetTree, Key, 17, 20, Pale));
	UHorizontalBoxSlot* S = Row->AddChildToHorizontalBox(Cap);
	S->SetVerticalAlignment(VAlign_Center);
}

void UHollowMenuWidget::AddRowText(UHorizontalBox* Row, const FText& Text, float LeftPad)
{
	UHorizontalBoxSlot* S = Row->AddChildToHorizontalBox(NewText(WidgetTree, Text, 18, 60, Pale));
	S->SetVerticalAlignment(VAlign_Center);
	S->SetPadding(FMargin(LeftPad, 0.0f, 0.0f, 0.0f));
}

TSharedRef<SWidget> UHollowMenuWidget::RebuildWidget()
{
	if (WidgetTree && !WidgetTree->RootWidget)
	{
		SetIsFocusable(true);
		UCanvasPanel* Root = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass());
		WidgetTree->RootWidget = Root;

		// darken the scene (more in the pause menu)
		UBorder* Shade = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass());
		Shade->SetBrushColor(FLinearColor(0.0f, 0.0f, 0.01f, bPauseMenu ? 0.65f : 0.35f));
		UCanvasPanelSlot* SS = Root->AddChildToCanvas(Shade);
		SS->SetAnchors(FAnchors(0.0f, 0.0f, 1.0f, 1.0f));
		SS->SetOffsets(FMargin(0.0f));

		// left column: title, buttons
		UVerticalBox* Column = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
		UCanvasPanelSlot* CS = Root->AddChildToCanvas(Column);
		CS->SetAnchors(FAnchors(0.0f, 0.5f));
		CS->SetAlignment(FVector2D(0.0f, 0.5f));
		CS->SetPosition(FVector2D(70.0f, -40.0f));
		CS->SetAutoSize(true);

		// the brush logo, then  -- Demo --
		UVerticalBoxSlot* LogoSlot = Column->AddChildToVerticalBox(NewImage(WidgetTree, TEXT("/Game/UI/T_TitleLogo.T_TitleLogo"),
			FVector2D(800.0f, 800.0f * 667.0f / 1918.0f)));
		LogoSlot->SetHorizontalAlignment(HAlign_Left);
		UHorizontalBox* TagRow = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
		UHorizontalBoxSlot* L1 = TagRow->AddChildToHorizontalBox(NewLine(WidgetTree, 95.0f));
		L1->SetVerticalAlignment(VAlign_Center);
		UHorizontalBoxSlot* TagText = TagRow->AddChildToHorizontalBox(NewText(WidgetTree,
			bPauseMenu ? NSLOCTEXT("Hollowlight", "Paused", "Paused") : NSLOCTEXT("Hollowlight", "Demo", "Demo"), 22, 80, Scarf, true));
		TagText->SetPadding(FMargin(18.0f, 0.0f));
		TagText->SetVerticalAlignment(VAlign_Center);
		UHorizontalBoxSlot* L2 = TagRow->AddChildToHorizontalBox(NewLine(WidgetTree, 95.0f));
		L2->SetVerticalAlignment(VAlign_Center);
		UVerticalBoxSlot* Tag = Column->AddChildToVerticalBox(TagRow);
		Tag->SetPadding(FMargin(30.0f, 0.0f, 0.0f, 22.0f));

		UTextBlock* T = nullptr;
		MainPage = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
		Column->AddChildToVerticalBox(MainPage);
		AddButton(MainPage, bPauseMenu ? NSLOCTEXT("Hollowlight", "Resume", "Resume") : NSLOCTEXT("Hollowlight", "Start", "Start"), T)
			->OnClicked.AddDynamic(this, &UHollowMenuWidget::OnStart);
		if (!bPauseMenu)
		{
			AddButton(MainPage, NSLOCTEXT("Hollowlight", "Chapters", "Chapters"), T)->OnClicked.AddDynamic(this, &UHollowMenuWidget::OnChapters);
		}
		AddButton(MainPage, NSLOCTEXT("Hollowlight", "Settings", "Settings"), T)->OnClicked.AddDynamic(this, &UHollowMenuWidget::OnSettings);
		if (bPauseMenu)
		{
			AddButton(MainPage, NSLOCTEXT("Hollowlight", "Restart", "Restart"), T)->OnClicked.AddDynamic(this, &UHollowMenuWidget::OnRestart);
		}
		else
		{
			AddButton(MainPage, NSLOCTEXT("Hollowlight", "Credits", "Credits"), T)->OnClicked.AddDynamic(this, &UHollowMenuWidget::OnCredits);
		}
		AddButton(MainPage, NSLOCTEXT("Hollowlight", "Quit", "Quit"), T)->OnClicked.AddDynamic(this, &UHollowMenuWidget::OnQuit);

		SettingsPage = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
		Column->AddChildToVerticalBox(SettingsPage);
		UTextBlock* Out = nullptr;
		AddButton(SettingsPage, FText::GetEmpty(), Out)->OnClicked.AddDynamic(this, &UHollowMenuWidget::OnVolume);
		VolumeText = Out;
		AddButton(SettingsPage, FText::GetEmpty(), Out)->OnClicked.AddDynamic(this, &UHollowMenuWidget::OnWindow);
		WindowText = Out;
		AddButton(SettingsPage, FText::GetEmpty(), Out)->OnClicked.AddDynamic(this, &UHollowMenuWidget::OnQuality);
		QualityText = Out;
		AddButton(SettingsPage, FText::GetEmpty(), Out)->OnClicked.AddDynamic(this, &UHollowMenuWidget::OnFps);
		FpsText = Out;
		AddButton(SettingsPage, NSLOCTEXT("Hollowlight", "Back", "Back"), T)->OnClicked.AddDynamic(this, &UHollowMenuWidget::OnBack);
		SettingsPage->SetVisibility(ESlateVisibility::Collapsed);
		RefreshSettingsText();

		// Chapters: jump straight into a chapter (title menu only)
		ChaptersPage = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
		Column->AddChildToVerticalBox(ChaptersPage);
		AddButton(ChaptersPage, NSLOCTEXT("Hollowlight", "Chapter1", "Chapter One   The Lost Forest"), T)->OnClicked.AddDynamic(this, &UHollowMenuWidget::OnChapter1);
		AddButton(ChaptersPage, NSLOCTEXT("Hollowlight", "Chapter2", "Chapter Two   The Sunken Ruins"), T)->OnClicked.AddDynamic(this, &UHollowMenuWidget::OnChapter2);
		AddButton(ChaptersPage, NSLOCTEXT("Hollowlight", "Chapter3", "Chapter Three   The Silent Sands"), T)->OnClicked.AddDynamic(this, &UHollowMenuWidget::OnChapter3);
		AddButton(ChaptersPage, NSLOCTEXT("Hollowlight", "Back", "Back"), T)->OnClicked.AddDynamic(this, &UHollowMenuWidget::OnBack);
		ChaptersPage->SetVisibility(ESlateVisibility::Collapsed);

		// Credits: its own page, reached from the title menu
		CreditsPage = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
		Column->AddChildToVerticalBox(CreditsPage);
		auto CreditLine = [this](const FText& Text, int32 Size, const FLinearColor& Color, float Top, bool bBold = false)
		{
			UTextBlock* L = NewText(WidgetTree, Text, Size, Size > 20 ? 60 : 20, Color, bBold);
			L->SetAutoWrapText(true);
			USizeBox* Wrap = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
			Wrap->SetMaxDesiredWidth(760.0f);
			Wrap->SetContent(L);
			UVerticalBoxSlot* S = CreditsPage->AddChildToVerticalBox(Wrap);
			S->SetPadding(FMargin(34.0f, Top, 0.0f, 0.0f));
		};
		CreditLine(NSLOCTEXT("Hollowlight", "CrStudio", "A LIFE GLITCH TOONS PRODUCTION"), 24, Scarf, 0.0f, true);
		CreditLine(NSLOCTEXT("Hollowlight", "CrMadeBy", "Game, story, art, music and sound by Life Glitch Toons"), 18, Pale, 14.0f);
		CreditLine(NSLOCTEXT("Hollowlight", "CrSoundsHead", "Additional sounds"), 15, Dim, 22.0f, true);
		CreditLine(NSLOCTEXT("Hollowlight", "CrWater", "\"Water Step Splashes\" (Yo Frankie!) by Blender Foundation - CC-BY 3.0"), 15, Pale, 4.0f);
		CreditLine(NSLOCTEXT("Hollowlight", "CrFontsHead", "Fonts"), 15, Dim, 16.0f, true);
		CreditLine(NSLOCTEXT("Hollowlight", "CrFonts", "Crimson Text by Sebastian Kosch - SIL Open Font License 1.1\nPermanent Marker by Font Diner - Apache License 2.0"), 15, Pale, 4.0f);
		CreditLine(NSLOCTEXT("Hollowlight", "CrEngine", "Made with Unreal Engine"), 15, Dim, 16.0f);
		UVerticalBoxSlot* BackGap = CreditsPage->AddChildToVerticalBox(WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass()));
		BackGap->SetPadding(FMargin(0.0f, 14.0f, 0.0f, 0.0f));
		AddButton(CreditsPage, NSLOCTEXT("Hollowlight", "Back", "Back"), T)->OnClicked.AddDynamic(this, &UHollowMenuWidget::OnBack);
		CreditsPage->SetVisibility(ESlateVisibility::Collapsed);

		// controls hint, bottom left
		UHorizontalBox* Hint = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass());
		AddKeyCap(Hint, NSLOCTEXT("Hollowlight", "KeyA", "A"));
		AddRowText(Hint, NSLOCTEXT("Hollowlight", "Slash", "/"), 6.0f);
		AddKeyCap(Hint, NSLOCTEXT("Hollowlight", "KeyD", "D"));
		AddRowText(Hint, NSLOCTEXT("Hollowlight", "Move", "Move"), 16.0f);
		AddRowText(Hint, FText::GetEmpty(), 30.0f);
		AddKeyCap(Hint, NSLOCTEXT("Hollowlight", "KeyW", "W"));
		AddRowText(Hint, NSLOCTEXT("Hollowlight", "Slash", "/"), 6.0f);
		AddKeyCap(Hint, NSLOCTEXT("Hollowlight", "KeySpace", "Space"));
		AddRowText(Hint, NSLOCTEXT("Hollowlight", "Jump", "Jump"), 16.0f);
		AddRowText(Hint, FText::GetEmpty(), 30.0f);
		AddKeyCap(Hint, NSLOCTEXT("Hollowlight", "KeyCtrl", "Ctrl"));
		AddRowText(Hint, NSLOCTEXT("Hollowlight", "Sneak", "Sneak"), 16.0f);
		AddRowText(Hint, NSLOCTEXT("Hollowlight", "Hold", "Hold"), 40.0f);
		AddRowText(Hint, FText::GetEmpty(), 8.0f);
		AddKeyCap(Hint, NSLOCTEXT("Hollowlight", "KeyF", "F"));
		AddRowText(Hint, NSLOCTEXT("Hollowlight", "Grab", "Grab"), 16.0f);
		AddRowText(Hint, FText::GetEmpty(), 30.0f);
		AddKeyCap(Hint, NSLOCTEXT("Hollowlight", "KeyP", "P"));
		AddRowText(Hint, NSLOCTEXT("Hollowlight", "Pause", "Pause"), 16.0f);
		UCanvasPanelSlot* HS = Root->AddChildToCanvas(Hint);
		HS->SetAnchors(FAnchors(0.0f, 1.0f));
		HS->SetAlignment(FVector2D(0.0f, 1.0f));
		HS->SetPosition(FVector2D(100.0f, -55.0f));
		HS->SetAutoSize(true);
#if PLATFORM_ANDROID || PLATFORM_IOS
		Hint->SetVisibility(ESlateVisibility::Collapsed);   // phones use the on-screen buttons, no keys to show
#endif
	}
	return Super::RebuildWidget();
}

void UHollowMenuWidget::FocusFirst()
{
	UVerticalBox* Page = SettingsPage && SettingsPage->GetVisibility() == ESlateVisibility::Visible ? SettingsPage
		: ChaptersPage && ChaptersPage->GetVisibility() == ESlateVisibility::Visible ? ChaptersPage : MainPage;
	if (Page && Page->GetChildrenCount() > 0)
	{
		Page->GetChildAt(0)->SetKeyboardFocus();
	}
}

void UHollowMenuWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	Age += InDeltaTime;
	SetRenderOpacity(FMath::Clamp(Age / 0.6f, 0.0f, 1.0f));
	// the selected button (mouse or keyboard / pad) gets the red brush stroke behind it
	// hovered wins, then keyboard / pad focus; otherwise the last one stays selected
	for (int32 i = 0; i < Buttons.Num(); ++i)
	{
		if (Buttons[i]->HasKeyboardFocus() && Buttons[i]->IsVisible())
		{
			Selected = i;
		}
	}
	for (int32 i = 0; i < Buttons.Num(); ++i)
	{
		if (Buttons[i]->IsHovered())
		{
			Selected = i;
		}
	}
	if (!Buttons.IsValidIndex(Selected) || !Buttons[Selected]->GetParent() || !Buttons[Selected]->GetParent()->IsVisible())
	{
		// first button of the page on screen
		UVerticalBox* Page = SettingsPage && SettingsPage->IsVisible() ? SettingsPage
			: ChaptersPage && ChaptersPage->IsVisible() ? ChaptersPage : MainPage;
		Selected = Page ? Buttons.IndexOfByKey(Cast<UButton>(Page->GetChildAt(0))) : 0;
	}
	for (int32 i = 0; i < Buttons.Num(); ++i)
	{
		const bool bOn = i == Selected;
		Labels[i]->SetColorAndOpacity(FSlateColor(bOn ? Bright : Pale));
		StrokeAlpha[i] = FMath::FInterpConstantTo(StrokeAlpha[i], bOn ? 1.0f : 0.0f, InDeltaTime, 7.0f);
		Strokes[i]->SetRenderOpacity(StrokeAlpha[i]);
		// the stroke sweeps in from the left
		Strokes[i]->SetRenderTransformPivot(FVector2D(0.0f, 0.5f));
		Strokes[i]->SetRenderScale(FVector2D(0.6f + 0.4f * FMath::InterpEaseOut(0.0f, 1.0f, StrokeAlpha[i], 2.0f), 1.0f));
	}
}

FReply UHollowMenuWidget::NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent)
{
	const FKey Key = InKeyEvent.GetKey();
	if (Key == EKeys::Escape || Key == EKeys::P || Key == EKeys::Gamepad_Special_Right || Key == EKeys::Gamepad_FaceButton_Right)
	{
		if (SettingsPage->GetVisibility() == ESlateVisibility::Visible || ChaptersPage->GetVisibility() == ESlateVisibility::Visible
			|| CreditsPage->GetVisibility() == ESlateVisibility::Visible)
		{
			OnBack();
		}
		else if (bPauseMenu)
		{
			OnStart();
		}
		return FReply::Handled();
	}
	return Super::NativeOnKeyDown(InGeometry, InKeyEvent);
}

void UHollowMenuWidget::ShowSettings(bool bShow)
{
	MainPage->SetVisibility(bShow ? ESlateVisibility::Collapsed : ESlateVisibility::Visible);
	SettingsPage->SetVisibility(bShow ? ESlateVisibility::Visible : ESlateVisibility::Collapsed);
	CreditsPage->SetVisibility(ESlateVisibility::Collapsed);
	ChaptersPage->SetVisibility(ESlateVisibility::Collapsed);
	FocusFirst();
}

void UHollowMenuWidget::RefreshSettingsText()
{
	UGameUserSettings* S = GEngine ? GEngine->GetGameUserSettings() : nullptr;
	VolumeText->SetText(FText::Format(NSLOCTEXT("Hollowlight", "VolumeFmt", "Volume   {0}%"),
		FText::AsNumber(FMath::RoundToInt(AHollowMenu::GetVolume() * 100.0f))));
	WindowText->SetText(FText::Format(NSLOCTEXT("Hollowlight", "WindowFmt", "Window   {0}"),
		WindowName(S ? S->GetFullscreenMode() : EWindowMode::Windowed)));
	QualityText->SetText(FText::Format(NSLOCTEXT("Hollowlight", "QualityFmt", "Quality   {0}"),
		QualityName(S ? S->GetOverallScalabilityLevel() : 2)));
	FpsText->SetText(AHollowMenu::GetShowFps() ? NSLOCTEXT("Hollowlight", "FpsOn", "FPS counter   On")
		: NSLOCTEXT("Hollowlight", "FpsOff", "FPS counter   Off"));
}

void UHollowMenuWidget::OnFps()
{
	if (Owner.IsValid()) { Owner->SetShowFps(!AHollowMenu::GetShowFps()); }
	RefreshSettingsText();
}

void UHollowMenuWidget::OnStart() { if (Owner.IsValid()) { if (bPauseMenu) { Owner->CloseMenu(); } else { Owner->StartGame(); } } }
void UHollowMenuWidget::OnSettings() { ShowSettings(true); }
void UHollowMenuWidget::OnBack() { ShowSettings(false); }

void UHollowMenuWidget::OnCredits()
{
	MainPage->SetVisibility(ESlateVisibility::Collapsed);
	SettingsPage->SetVisibility(ESlateVisibility::Collapsed);
	ChaptersPage->SetVisibility(ESlateVisibility::Collapsed);
	CreditsPage->SetVisibility(ESlateVisibility::Visible);
	FocusFirst();
}

void UHollowMenuWidget::OnChapters()
{
	MainPage->SetVisibility(ESlateVisibility::Collapsed);
	SettingsPage->SetVisibility(ESlateVisibility::Collapsed);
	CreditsPage->SetVisibility(ESlateVisibility::Collapsed);
	ChaptersPage->SetVisibility(ESlateVisibility::Visible);
	FocusFirst();
}

void UHollowMenuWidget::OnChapter1() { if (Owner.IsValid()) { Owner->OpenChapter(TEXT("/Game/Forest/Lvl_Forest01")); } }
void UHollowMenuWidget::OnChapter2() { if (Owner.IsValid()) { Owner->OpenChapter(TEXT("/Game/Ruins/Lvl_Ruins02")); } }
void UHollowMenuWidget::OnChapter3() { if (Owner.IsValid()) { Owner->OpenChapter(TEXT("/Game/Desert/Lvl_Desert03")); } }
void UHollowMenuWidget::OnRestart() { if (Owner.IsValid()) { Owner->RestartLevel(); } }

void UHollowMenuWidget::OnQuit()
{
	if (bPauseMenu && Owner.IsValid())
	{
		// from the pause menu, Quit goes back to the title menu
		UGameplayStatics::SetGamePaused(this, false);
		// the title menu lives in the first chapter's level
		const FSoftObjectPath Title(UGameMapsSettings::GetGameDefaultMap());
		UGameplayStatics::OpenLevel(this, FName(*Title.GetLongPackageName()));
		return;
	}
	UKismetSystemLibrary::QuitGame(this, GetOwningPlayer(), EQuitPreference::Quit, false);
}

void UHollowMenuWidget::OnVolume()
{
	// 100 -> 80 -> 60 -> 40 -> 20 -> 0 -> 100
	float V = AHollowMenu::GetVolume() - 0.2f;
	if (V < -0.01f) { V = 1.0f; }
	if (Owner.IsValid()) { Owner->SetVolume(FMath::Max(V, 0.0f)); }
	RefreshSettingsText();
}

void UHollowMenuWidget::OnWindow()
{
	if (UGameUserSettings* S = GEngine->GetGameUserSettings())
	{
		const EWindowMode::Type Next = S->GetFullscreenMode() == EWindowMode::Fullscreen ? EWindowMode::WindowedFullscreen
			: S->GetFullscreenMode() == EWindowMode::WindowedFullscreen ? EWindowMode::Windowed : EWindowMode::Fullscreen;
		S->SetFullscreenMode(Next);
		if (Next != EWindowMode::Windowed)
		{
			S->SetScreenResolution(S->GetDesktopResolution());
		}
		S->ApplySettings(false);
		S->SaveSettings();
	}
	RefreshSettingsText();
}

void UHollowMenuWidget::OnQuality()
{
	if (UGameUserSettings* S = GEngine->GetGameUserSettings())
	{
		const int32 Current = FMath::Clamp(S->GetOverallScalabilityLevel(), 0, 3);
		S->SetOverallScalabilityLevel((Current + 1) % 4);
		S->SetResolutionScaleNormalized(1.0f);   // quality never lowers the render resolution (blurry)
		S->ApplySettings(false);
		S->SaveSettings();
	}
	RefreshSettingsText();
}

// ---------------------------------------------------------------- actor

AHollowMenu::AHollowMenu()
{
	PrimaryActorTick.bCanEverTick = true;
	SetTickableWhenPaused(true);
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
}

float AHollowMenu::GetVolume()
{
	float V = 1.0f;
	GConfig->GetFloat(ConfigSection, TEXT("MasterVolume"), V, GGameUserSettingsIni);
	return FMath::Clamp(V, 0.0f, 1.0f);
}

void AHollowMenu::SetVolume(float Volume)
{
	GConfig->SetFloat(ConfigSection, TEXT("MasterVolume"), Volume, GGameUserSettingsIni);
	GConfig->Flush(false, GGameUserSettingsIni);
	if (FAudioDeviceHandle Device = GetWorld()->GetAudioDevice())
	{
		Device->SetTransientPrimaryVolume(Volume);
	}
}

void AHollowMenu::BeginPlay()
{
	Super::BeginPlay();
	SetVolume(GetVolume());
	FixVideoSettings();
#if PLATFORM_ANDROID || PLATFORM_IOS
	// phones have no Lumen bounce light, so the swamp reads much darker than on PC: lift the exposure a little
	bool bAnyUnbound = false;
	for (TActorIterator<APostProcessVolume> It(GetWorld()); It; ++It)
	{
		FPostProcessSettings& PP = It->Settings;
		PP.AutoExposureBias = (PP.bOverride_AutoExposureBias ? PP.AutoExposureBias : 0.0f) + MobileBrightness;
		PP.bOverride_AutoExposureBias = true;
		bAnyUnbound |= It->bUnbound;
	}
	if (!bAnyUnbound)
	{
		if (APostProcessVolume* V = GetWorld()->SpawnActor<APostProcessVolume>())
		{
			V->bUnbound = true;
			V->Priority = -100.0f;
			V->Settings.bOverride_AutoExposureBias = true;
			V->Settings.AutoExposureBias = MobileBrightness;
		}
	}
#endif
	bFpsLog = FParse::Param(FCommandLine::Get(), TEXT("fpslog"));
	SetShowFps(GetShowFps());

	// "play again" from the ending skips the title menu
	const AGameModeBase* Mode = GetWorld()->GetAuthGameMode();
	if (!(Mode && UGameplayStatics::HasOption(Mode->OptionsString, TEXT("nomenu"))))
	{
		OpenMenu(false);
	}
	else
	{
		// restarted from the pause menu: the viewport still has the menu's UI-only input and mouse cursor, so give
		// the child back to the player (otherwise the game sits there and no key does anything)
		CloseMenu();
		APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
		if (!ChapterTitle.IsEmpty() && PC)
		{
			if (UHollowHintWidget* W = CreateWidget<UHollowHintWidget>(PC, UHollowHintWidget::StaticClass()))
			{
				W->Message = ChapterTitle;
				W->ShowTime = 5.0f;
				W->FadeIn = 1.5f;
				W->Anchor = FVector2D(0.5f, 0.2f);
				W->FontSize = 34;
				W->bBold = true;
				W->Spacing = 200;
				W->AddToViewport(49);
			}
		}
	}
}

void AHollowMenu::StartGameMusic()
{
	if (GameMusic)
	{
		return;
	}
	if (USoundBase* Music = LoadObject<USoundBase>(nullptr, TEXT("/Game/Intro/Music/M_Gameplay.M_Gameplay"), nullptr, LOAD_NoWarn | LOAD_Quiet))
	{
		// keeps playing through the pause menu; looping is set on the sound wave
		GameMusic = UGameplayStatics::SpawnSound2D(this, Music, GameMusicVolume, 1.0f, 0.0f, nullptr, true, false);
		if (GameMusic)
		{
			GameMusic->bIsUISound = true;
			GameMusic->FadeIn(5.0f, GameMusicVolume);
		}
	}
}

void AHollowMenu::EndPlay(const EEndPlayReason::Type Reason)
{
	if (FpsRoot.IsValid() && GEngine && GEngine->GameViewport)
	{
		GEngine->GameViewport->RemoveViewportWidgetContent(FpsRoot.ToSharedRef());
	}
	FpsRoot.Reset();
	FpsWidget.Reset();
	Super::EndPlay(Reason);
}

void AHollowMenu::FixVideoSettings()
{
	UGameUserSettings* S = GEngine ? GEngine->GetGameUserSettings() : nullptr;
	if (!S)
	{
		return;
	}
	bool bChanged = false;
	if (S->GetResolutionScaleNormalized() < 0.99f)
	{
		S->SetResolutionScaleNormalized(1.0f);
		bChanged = true;
	}
	const FIntPoint Desk = S->GetDesktopResolution();
	if (S->GetFullscreenMode() != EWindowMode::Windowed && Desk.X > 0 && S->GetScreenResolution().X < Desk.X)
	{
		S->SetScreenResolution(Desk);
		bChanged = true;
	}
	if (bChanged)
	{
		S->ApplySettings(false);
		S->SaveSettings();
	}
}

bool AHollowMenu::GetShowFps()
{
	bool b = false;
	GConfig->GetBool(ConfigSection, TEXT("ShowFps"), b, GGameUserSettingsIni);
	return b;
}

void AHollowMenu::SetShowFps(bool bShow)
{
	GConfig->SetBool(ConfigSection, TEXT("ShowFps"), bShow, GGameUserSettingsIni);
	GConfig->Flush(false, GGameUserSettingsIni);
	UGameViewportClient* VP = GEngine ? GEngine->GameViewport : nullptr;
	if (!VP)
	{
		return;
	}
	if (bShow && !FpsRoot.IsValid())
	{
		FpsRoot = SNew(SBox).HAlign(HAlign_Right).VAlign(VAlign_Top).Padding(FMargin(0.0f, 12.0f, 16.0f, 0.0f))
			[
				SAssignNew(FpsWidget, STextBlock)
				.Font(FCoreStyle::GetDefaultFontStyle("Bold", 14))
				.ColorAndOpacity(FLinearColor(0.85f, 0.9f, 0.6f))
				.ShadowOffset(FVector2D(1.0f, 1.0f))
				.Text(FText::FromString(TEXT("-- fps")))
			];
		VP->AddViewportWidgetContent(FpsRoot.ToSharedRef(), 100);
	}
	else if (!bShow && FpsRoot.IsValid())
	{
		VP->RemoveViewportWidgetContent(FpsRoot.ToSharedRef());
		FpsRoot.Reset();
		FpsWidget.Reset();
	}
}

void AHollowMenu::UpdateFps()
{
	const float Dt = (float)FApp::GetDeltaTime();
	FpsTime += Dt;
	FpsLogTime += Dt;
	++FpsFrames;
	FpsWorst = FMath::Max(FpsWorst, Dt);
	if (FpsTime < 0.5f)
	{
		return;
	}
	const float Fps = FpsFrames / FpsTime;
	const float GpuMs = FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles(0));
	if (FpsWidget.IsValid())
	{
		FpsWidget->SetText(FText::FromString(FString::Printf(TEXT("%.0f fps  (GPU %.1f ms)"), Fps, GpuMs)));
	}
	if (bFpsLog)
	{
		const UGameUserSettings* S = GEngine->GetGameUserSettings();
		const FIntPoint R = S ? S->GetScreenResolution() : FIntPoint::ZeroValue;
		FFileHelper::SaveStringToFile(FString::Printf(TEXT("%.1f fps=%.1f worst_ms=%.1f gpu_ms=%.1f res=%dx%d scale=%.2f level=%d\n"),
			FpsLogTime, Fps, FpsWorst * 1000.0f, GpuMs, R.X, R.Y, S ? S->GetResolutionScaleNormalized() : -1.0f,
			S ? S->GetOverallScalabilityLevel() : -2), *(FPaths::ProjectSavedDir() / TEXT("fps.txt")),
			FFileHelper::EEncodingOptions::AutoDetect, &IFileManager::Get(), FILEWRITE_Append);
	}
	FpsTime = 0.0f;
	FpsFrames = 0;
	FpsWorst = 0.0f;
}

void AHollowMenu::OpenMenu(bool bPause)
{
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	if (!PC || Menu)
	{
		return;
	}
	Menu = CreateWidget<UHollowMenuWidget>(PC, UHollowMenuWidget::StaticClass());
	Menu->bPauseMenu = bPause;
	Menu->Owner = this;
	Menu->AddToViewport(50);
	if (bPause)
	{
		UGameplayStatics::SetGamePaused(this, true);
	}
	if (ACharacter* Child = UGameplayStatics::GetPlayerCharacter(this, 0))
	{
		Child->DisableInput(PC);
	}
	FInputModeUIOnly Mode;
	Mode.SetWidgetToFocus(Menu->TakeWidget());
	PC->SetInputMode(Mode);
	PC->SetShowMouseCursor(true);
	Menu->FocusFirst();
}

void AHollowMenu::CloseMenu()
{
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	if (Menu)
	{
		Menu->RemoveFromParent();
		Menu = nullptr;
	}
	UGameplayStatics::SetGamePaused(this, false);
	if (PC)
	{
		PC->SetInputMode(FInputModeGameOnly());
		PC->SetShowMouseCursor(false);
		if (ACharacter* Child = UGameplayStatics::GetPlayerCharacter(this, 0))
		{
			Child->EnableInput(PC);
		}
	}
	StartGameMusic();
}

void AHollowMenu::StartGame()
{
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	UHollowComicAsset* Comic = IntroComic ? IntroComic.Get()
		: LoadObject<UHollowComicAsset>(nullptr, TEXT("/Game/Intro/Comic/DA_IntroComic.DA_IntroComic"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (!bPlayIntro || !PC || !Comic || Comic->Panels.Num() == 0 || ComicWidget)
	{
		CloseMenu();
		return;
	}
	if (Menu)
	{
		Menu->RemoveFromParent();
		Menu = nullptr;
	}
	ComicWidget = CreateWidget<UHollowComicWidget>(PC, UHollowComicWidget::StaticClass());
	ComicWidget->AddToViewport(60);
	ComicWidget->OnDone.BindUObject(this, &AHollowMenu::IntroDone);
	ComicWidget->Play(Comic);
	FInputModeUIOnly Mode;
	Mode.SetWidgetToFocus(ComicWidget->TakeWidget());
	PC->SetInputMode(Mode);
	PC->SetShowMouseCursor(false);
}

void AHollowMenu::IntroDone()
{
	if (ComicWidget)
	{
		ComicWidget->RemoveFromParent();
		ComicWidget = nullptr;
	}
	CloseMenu();
}

void AHollowMenu::OpenChapter(const FString& Level)
{
	if (Menu)
	{
		Menu->RemoveFromParent();
		Menu = nullptr;
	}
	if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0))
	{
		PC->SetInputMode(FInputModeGameOnly());
		PC->SetShowMouseCursor(false);
	}
	UGameplayStatics::SetGamePaused(this, false);
	UGameplayStatics::OpenLevel(this, FName(*Level), true, TEXT("nomenu"));
}

void AHollowMenu::RestartLevel()
{
	if (Menu)
	{
		Menu->RemoveFromParent();
		Menu = nullptr;
	}
	if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0))
	{
		PC->SetInputMode(FInputModeGameOnly());
		PC->SetShowMouseCursor(false);
	}
	UGameplayStatics::SetGamePaused(this, false);
	UGameplayStatics::OpenLevel(this, FName(*UGameplayStatics::GetCurrentLevelName(this)), true, TEXT("nomenu"));
}

void AHollowMenu::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	UpdateFps();
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	const ACharacter* Child = UGameplayStatics::GetPlayerCharacter(this, 0);
	// not during the ending / respawn freezes (his input is off then)
	if (!Menu && PC && Child && Child->InputEnabled() && (PC->WasInputKeyJustPressed(EKeys::Escape) || PC->WasInputKeyJustPressed(EKeys::P)
		|| PC->WasInputKeyJustPressed(EKeys::Gamepad_Special_Right)))
	{
		OpenMenu(true);
	}
}
