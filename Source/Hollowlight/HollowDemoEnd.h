// Hollowlight - end of the demo: when the child walks past TriggerX he keeps walking on his own while the screen fades
// to black, a soft chord plays and the title card appears. A key press (or a timeout) restarts the level.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Blueprint/UserWidget.h"
#include "HollowDemoEnd.generated.h"

class UTextBlock;
class UBorder;
class USoundBase;

/** Full-screen black card with the title, built in code (no widget asset needed) */
UCLASS()
class UHollowEndWidget : public UUserWidget
{
	GENERATED_BODY()

public:

	/** Seconds since the card appeared; drives all the fades */
	float Age = 0.0f;

	TWeakObjectPtr<class AHollowDemoEnd> Owner;

protected:

	UFUNCTION()
	void OnWishlist();

	/** "Wishlist on Steam" on a red brush stroke */
	UPROPERTY(Transient)
	TObjectPtr<class UButton> Wishlist;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> WishlistText;

	virtual TSharedRef<SWidget> RebuildWidget() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;

	UPROPERTY(Transient)
	TObjectPtr<UBorder> Black;

	UPROPERTY(Transient)
	TObjectPtr<class UWidget> Title;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> Sub;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> Hint;

	UPROPERTY(Transient)
	TObjectPtr<UTextBlock> Credit;
};

UCLASS(Config=Game)
class AHollowDemoEnd : public AActor
{
	GENERATED_BODY()

public:

	AHollowDemoEnd();

	virtual void Tick(float DeltaSeconds) override;

	/** Opens the store page in the browser / Steam (and stops the automatic restart) */
	void OpenStore();

	/** The store page for "Wishlist on Steam" - set in DefaultGame.ini [/Script/Hollowlight.HollowDemoEnd] */
	UPROPERTY(Config, EditAnywhere, Category="Demo End")
	FString StoreURL = TEXT("https://store.steampowered.com/search/?term=Hollowlight");

	/** The next chapter's level (e.g. /Game/Ruins/Lvl_Ruins02). Set: the card says the chapter is complete and
	 *  "continue" loads it. Empty: the demo ends and "play again" restarts this level. */
	UPROPERTY(EditAnywhere, Category="Demo End")
	FString NextLevel;

	/** Card line under the logo when NextLevel is set */
	UPROPERTY(EditAnywhere, Category="Demo End")
	FText ChapterDoneText = NSLOCTEXT("Hollowlight", "ChapterDone", "End of chapter one.");

protected:

	/** The ending starts when the child passes this X */
	UPROPERTY(EditAnywhere, Category="Demo End", meta = (Units = "cm"))
	float TriggerX = 12700.0f;

	/** Seconds he keeps walking on his own into the dark */
	UPROPERTY(EditAnywhere, Category="Demo End", meta = (Units = "s"))
	float WalkOutTime = 3.5f;

	/** The closing shot: once he steps past TriggerX the camera pulls back to this distance and lifts by EndZOffset
	 *  over ZoomTime seconds (the bridge, the water and the moon in one picture) before the title card fades in */
	UPROPERTY(EditAnywhere, Category="Demo End", meta = (Units = "cm"))
	float EndZoom = 2300.0f;

	UPROPERTY(EditAnywhere, Category="Demo End", meta = (Units = "cm"))
	float EndZOffset = 420.0f;

	UPROPERTY(EditAnywhere, Category="Demo End", meta = (Units = "s"))
	float ZoomTime = 6.0f;

	/** The closing shot thins the swamp fog to this share, so the sky over the bridge is clear and the moon shines */
	UPROPERTY(EditAnywhere, Category="Demo End", meta = (ClampMin = 0, ClampMax = 1))
	float EndFogScale = 0.3f;

	/** Seconds of the closing shot before the title card starts to fade in */
	UPROPERTY(EditAnywhere, Category="Demo End", meta = (Units = "s"))
	float CardDelay = 8.0f;

	/** How far right the camera may follow him (the level camera stops at the lab otherwise) */
	UPROPERTY(EditAnywhere, Category="Demo End", meta = (Units = "cm"))
	float CameraMaxX = 52000.0f;

	/** Played once when the ending starts */
	UPROPERTY(EditAnywhere, Category="Demo End")
	TObjectPtr<USoundBase> EndSound;

	/** A key press restarts after this long; the level restarts by itself after RestartTime */
	UPROPERTY(EditAnywhere, Category="Demo End", meta = (Units = "s"))
	float SkipAfter = 10.0f;

	UPROPERTY(EditAnywhere, Category="Demo End", meta = (Units = "s"))
	float RestartTime = 30.0f;

	/** Optional: something that opens during the closing shot (chapter 2: the Guardian's red eye). Closed (flat in Z,
	 *  its lights off) until the ending starts, then it opens over RevealTime after RevealDelay */
	UPROPERTY(EditAnywhere, Category="Demo End|Reveal")
	TObjectPtr<AActor> RevealActor;

	UPROPERTY(EditAnywhere, Category="Demo End|Reveal", meta = (Units = "s"))
	float RevealDelay = 2.5f;

	UPROPERTY(EditAnywhere, Category="Demo End|Reveal", meta = (Units = "s"))
	float RevealTime = 2.5f;

	UPROPERTY(EditAnywhere, Category="Demo End|Reveal")
	TObjectPtr<USoundBase> RevealSound;

private:

	void UpdateReveal(float Alpha);
	bool bRevealInit = false;
	bool bRevealSound = false;
	FVector RevealScale = FVector::OneVector;
	TArray<TPair<TWeakObjectPtr<class ULightComponent>, float>> RevealLights;

	UPROPERTY(Transient)
	TObjectPtr<UHollowEndWidget> Card;

	bool bEnded = false;
	bool bStoreOpened = false;
	float LastStoreTime = -100.0f;
	float Time = 0.0f;
	float StartZoom = -1.0f;
	float StartZOffset = 0.0f;
	TArray<TPair<TWeakObjectPtr<class UExponentialHeightFogComponent>, float>> Fogs;
};
