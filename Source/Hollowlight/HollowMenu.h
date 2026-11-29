// Hollowlight - title menu (Start / Settings / Quit) shown over the opening shot, and the pause menu
// (Resume / Settings / Restart / Quit) on Esc, P or the gamepad Menu button. The widgets are built in code.
// Settings: master volume, window mode, graphics quality; saved in GameUserSettings.ini.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Blueprint/UserWidget.h"
#include "HollowMenu.generated.h"

class UButton;
class UTextBlock;
class UVerticalBox;
class UBorder;
class AHollowMenu;

UCLASS()
class UHollowMenuWidget : public UUserWidget
{
	GENERATED_BODY()

public:

	/** True = pause menu (Resume / Restart), false = title menu (Start) */
	bool bPauseMenu = false;

	TWeakObjectPtr<AHollowMenu> Owner;

	/** Puts keyboard / gamepad focus on the first button of the visible page */
	void FocusFirst();

protected:

	virtual TSharedRef<SWidget> RebuildWidget() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;
	virtual FReply NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent) override;

	UFUNCTION() void OnStart();
	UFUNCTION() void OnSettings();
	UFUNCTION() void OnRestart();
	UFUNCTION() void OnQuit();
	UFUNCTION() void OnVolume();
	UFUNCTION() void OnWindow();
	UFUNCTION() void OnQuality();
	UFUNCTION() void OnFps();
	UFUNCTION() void OnBack();
	UFUNCTION() void OnCredits();
	UFUNCTION() void OnChapters();
	UFUNCTION() void OnChapter1();
	UFUNCTION() void OnChapter2();
	UFUNCTION() void OnChapter3();

	UButton* AddButton(UVerticalBox* Box, const FText& Label, UTextBlock*& OutText);
	void RefreshSettingsText();
	void ShowSettings(bool bShow);

	UPROPERTY(Transient) TObjectPtr<UVerticalBox> MainPage;
	UPROPERTY(Transient) TObjectPtr<UVerticalBox> SettingsPage;
	UPROPERTY(Transient) TObjectPtr<UVerticalBox> CreditsPage;
	UPROPERTY(Transient) TObjectPtr<UVerticalBox> ChaptersPage;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> VolumeText;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> WindowText;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> QualityText;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> FpsText;
	UPROPERTY(Transient) TArray<TObjectPtr<UButton>> Buttons;
	UPROPERTY(Transient) TArray<TObjectPtr<UTextBlock>> Labels;
	/** Red brush stroke behind each button, shown when it is selected */
	UPROPERTY(Transient) TArray<TObjectPtr<class UImage>> Strokes;
	TArray<float> StrokeAlpha;
	int32 Selected = 0;

	void AddKeyCap(class UHorizontalBox* Row, const FText& Key);
	void AddRowText(class UHorizontalBox* Row, const FText& Text, float LeftPad);

	float Age = 0.0f;
};

UCLASS()
class AHollowMenu : public AActor
{
	GENERATED_BODY()

public:

	AHollowMenu();

	virtual void Tick(float DeltaSeconds) override;

	/** Title "Start" / pause "Resume": closes the menu and gives the child back to the player */
	UFUNCTION(BlueprintCallable, Category="Menu")
	void CloseMenu();

	/** Opens the title menu (bPause false) or the pause menu */
	UFUNCTION(BlueprintCallable, Category="Menu")
	void OpenMenu(bool bPause);

	/** Pause "Restart": reloads the level and goes straight into the game (no title menu) */
	UFUNCTION(BlueprintCallable, Category="Menu")
	void RestartLevel();

	/** Title "Chapters": straight into a chapter's level (no intro, no title menu) */
	UFUNCTION(BlueprintCallable, Category="Menu")
	void OpenChapter(const FString& Level);

	/** Title "Start": plays the opening comic (IntroComic, else /Game/Intro/Comic/DA_IntroComic) once, then the game */
	UFUNCTION(BlueprintCallable, Category="Menu")
	void StartGame();

	/** True while the title / pause menu or the opening comic is on screen (touch buttons hide then) */
	bool IsBlockingPlay() const { return Menu != nullptr || ComicWidget != nullptr; }

	/** The opening; empty = /Game/Intro/Comic/DA_IntroComic if it exists */
	UPROPERTY(EditAnywhere, Category="Menu")
	TObjectPtr<class UHollowComicAsset> IntroComic;

	/** Extra exposure (EV stops) on phones, which lack the PC's bounce light */
	UPROPERTY(EditAnywhere, Category="Menu")
	float MobileBrightness = 1.0f;

	/** Set false to go straight into play (tests) */
	UPROPERTY(EditAnywhere, Category="Menu")
	bool bPlayIntro = true;

	/** Shown big near the top when this chapter starts from the previous one (e.g. "Chapter Two") */
	UPROPERTY(EditAnywhere, Category="Menu")
	FText ChapterTitle;

	/** Master volume 0..1 (saved) */
	static float GetVolume();
	void SetVolume(float Volume);

	/** FPS counter in the top-right corner (Settings, saved) */
	static bool GetShowFps();
	void SetShowFps(bool bShow);

protected:

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	/** Repairs saved video settings that make the picture blurry (tiny render scale, low fullscreen resolution) */
	void FixVideoSettings();
	void UpdateFps();

	TSharedPtr<class STextBlock> FpsWidget;
	TSharedPtr<class SWidget> FpsRoot;
	float FpsTime = 0.0f;
	int32 FpsFrames = 0;
	float FpsWorst = 0.0f;
	float FpsLogTime = 0.0f;
	bool bFpsLog = false;

	UPROPERTY(Transient)
	TObjectPtr<UHollowMenuWidget> Menu;

	UPROPERTY(Transient)
	TObjectPtr<class UHollowComicWidget> ComicWidget;

	void IntroDone();

	/** Quiet epic music while playing (/Game/Intro/Music/M_Gameplay), started when the child is handed to the player */
	void StartGameMusic();

	UPROPERTY(EditAnywhere, Category="Menu")
	float GameMusicVolume = 0.22f;

	UPROPERTY(Transient)
	TObjectPtr<class UAudioComponent> GameMusic;
};
