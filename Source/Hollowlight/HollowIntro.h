// Hollowlight - the opening "The Red Scarf": a motion comic (pictures that slowly zoom / pan with subtitles,
// cross-fades and sounds) played when the player presses Start on the title menu, and AHollowPosedFigure, a posable
// character used to stage the comic pictures in the editor (Tools/intro_scenes.py).

#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "Engine/DataAsset.h"
#include "GameFramework/Actor.h"
#include "HollowIntro.generated.h"

class UImage;
class UBorder;
class UVerticalBox;
class UScaleBox;
class UTextBlock;
class USoundBase;
class UTexture2D;
class UAudioComponent;
class UPoseableMeshComponent;
class UStaticMeshComponent;
class UAnimSequence;

/** Moving detail drawn over a picture (motion-comic style "limited animation"). */
UENUM(BlueprintType)
enum class EHollowComicFx : uint8
{
	None,
	Rain,     // two layers of slanted streaks falling
	Snow,     // soft flakes drifting down
	Dust,     // warm motes rising (FxTint)
	Alarm,    // red light pulsing over the picture
};

/** How a picture comes in. */
UENUM(BlueprintType)
enum class EHollowComicCut : uint8
{
	Fade,     // cross-fade
	Slide,    // slides in from the right like turning to the next panel
	Flash,    // white flash, hard cut (shocks)
};

/** One picture of the opening. */
USTRUCT(BlueprintType)
struct FHollowComicPanel
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comic")
	TObjectPtr<UTexture2D> Image;

	/** Comic captions, popping in one after the other and staying until the picture changes.
	 *  "SISTER|Don't let go!" = a speech box (white, the name in red); plain text = a narration box (black, white
	 *  text, red edge). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comic")
	TArray<FText> Lines;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comic")
	float Seconds = 6.f;

	/** Zoom from / to (1 = picture just covers the screen) and pan from / to (fraction of the screen). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comic")
	float StartZoom = 1.03f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comic")
	float EndZoom = 1.12f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comic")
	FVector2D StartPan = FVector2D::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comic")
	FVector2D EndPan = FVector2D::ZeroVector;

	/** Picture shake (fraction of the screen) for slams and alarms. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comic")
	float Shake = 0.f;

	/** Played when the picture appears; faded out when it leaves. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comic")
	TObjectPtr<USoundBase> Sound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comic")
	float SoundVolume = 1.f;

	/** Music from this picture on (cross-fades when it differs from what is playing; empty = keep the current music). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comic")
	TObjectPtr<USoundBase> Music;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comic")
	float MusicVolume = 0.6f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comic")
	EHollowComicFx Fx = EHollowComicFx::None;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comic")
	FLinearColor FxTint = FLinearColor::White;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comic")
	EHollowComicCut Cut = EHollowComicCut::Fade;

	/** A big comic sound word ("SLAM!") that bursts onto the picture at SfxTime seconds. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comic")
	FText Sfx;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comic")
	float SfxTime = 1.f;

	/** Where the sound word sits (0..1 of the screen). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comic")
	FVector2D SfxPos = FVector2D(0.7f, 0.3f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comic")
	TObjectPtr<USoundBase> SfxSound;
};

/** The whole opening (DA_IntroComic, built by Tools/intro_import.py). */
UCLASS(BlueprintType)
class HOLLOWLIGHT_API UHollowComicAsset : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comic")
	TArray<FHollowComicPanel> Panels;

	/** Shown big after the last picture, before play starts. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comic")
	FText Objective;

	/** Music / drone under the whole opening. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comic")
	TObjectPtr<USoundBase> Music;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comic")
	float MusicVolume = 0.6f;

	/** Tiling overlay textures for the Fx (white on transparent, 512 px). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comic")
	TObjectPtr<UTexture2D> RainTexture;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Comic")
	TObjectPtr<UTexture2D> SnowTexture;
};

DECLARE_DELEGATE(FHollowComicDone);

/** Full-screen player for a UHollowComicAsset. Any key / click skips to the objective card. */
UCLASS()
class HOLLOWLIGHT_API UHollowComicWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	void Play(UHollowComicAsset* InComic);

	FHollowComicDone OnDone;

protected:
	virtual TSharedRef<SWidget> RebuildWidget() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;
	virtual FReply NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent) override;
	virtual FReply NativeOnMouseButtonDown(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent) override;

private:
	void Build();
	void StartPanel(int32 Index);
	void Place(UScaleBox* Box, float Zoom, const FVector2D& Pan, float Opacity, float OffsetX = 0.f);
	void AddCaption(const FText& Line, float Appear);
	void ClearCaptions();
	void SetFx(const FHollowComicPanel& Panel);
	void TickFx(const FHollowComicPanel& Panel, float Dt);
	void Skip();
	void Finish();

	UPROPERTY(Transient) TObjectPtr<UHollowComicAsset> Comic;
	UPROPERTY(Transient) TObjectPtr<UScaleBox> Front;
	UPROPERTY(Transient) TObjectPtr<UScaleBox> Back;
	UPROPERTY(Transient) TObjectPtr<UImage> FrontImage;
	UPROPERTY(Transient) TObjectPtr<UImage> BackImage;
	UPROPERTY(Transient) TObjectPtr<UBorder> SubBox;            // bottom subtitle strip: speaker name over the line
	UPROPERTY(Transient) TObjectPtr<UTextBlock> SubSpeaker;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> SubLine;
	UPROPERTY(Transient) TObjectPtr<UImage> FxFar;
	UPROPERTY(Transient) TObjectPtr<UImage> FxNear;
	UPROPERTY(Transient) TObjectPtr<UBorder> AlarmTint;
	UPROPERTY(Transient) TObjectPtr<UBorder> FlashCard;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> SfxText;
	UPROPERTY(Transient) TObjectPtr<UTextBlock> ObjectiveText;
	UPROPERTY(Transient) TObjectPtr<UImage> TitleLogo;          // the HOLLOWLIGHT brush logo, shown before the objective
	UPROPERTY(Transient) TObjectPtr<UTextBlock> SkipText;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> PanelSound;
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> MusicSound;
	UPROPERTY(Transient) TObjectPtr<USoundBase> CurrentMusic;

	TArray<FText> CaptionLines;
	TArray<float> CaptionTimes;
	int32 CaptionShown = -1;
	float CaptionAge = 0.f;
	float FxTime = 0.f;
	bool bSfxPlayed = false;
	int32 PanelIndex = -1;
	float PanelTime = 0.f;
	float EndTime = -1.f;          // >= 0 once on the objective card
	float BackZoom = 1.f;
	float FrozenZoom = 1.f;
	FVector2D FrozenPan = FVector2D::ZeroVector;
	bool bBackValid = false;
	FVector2D BackPan = FVector2D::ZeroVector;
	bool bDone = false;
};

/** A character for staging comic pictures in the editor: a posable skeletal mesh (pose from any animation frame,
 *  then single bones turned by hand) plus attached static / posable parts. Never used in game play. */
UCLASS()
class HOLLOWLIGHT_API AHollowPosedFigure : public AActor
{
	GENERATED_BODY()

public:
	AHollowPosedFigure();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Figure")
	TObjectPtr<UPoseableMeshComponent> Body;

	/** Body mesh; Material (optional) replaces every slot. */
	UFUNCTION(BlueprintCallable, Category = "Figure")
	void SetBody(USkeletalMesh* Mesh, UMaterialInterface* Material);

	/** Pose = this animation at Time (with the skeleton's retargeting, so child proportions stay). */
	UFUNCTION(BlueprintCallable, Category = "Figure")
	bool PoseFromAnim(UAnimSequence* Anim, float Time);

	/** Turns one bone by Delta (degrees) in its own space on top of the current pose. */
	UFUNCTION(BlueprintCallable, Category = "Figure")
	bool RotateBone(FName Bone, FRotator Delta);

	/** Same, turning about the PARENT's axes (handy for "swing the arm forward"). */
	UFUNCTION(BlueprintCallable, Category = "Figure")
	bool RotateBoneParent(FName Bone, FRotator Delta);

	UFUNCTION(BlueprintCallable, Category = "Figure")
	UStaticMeshComponent* AddPart(UStaticMesh* Mesh, FName Socket, FTransform Offset, UMaterialInterface* Material);

	/** A posable part (the scarf rig): its bones can be turned with RotatePartBone. */
	UFUNCTION(BlueprintCallable, Category = "Figure")
	UPoseableMeshComponent* AddPosedPart(USkeletalMesh* Mesh, FName Socket, FTransform Offset, UMaterialInterface* Material);

	UFUNCTION(BlueprintCallable, Category = "Figure")
	static bool RotatePartBone(UPoseableMeshComponent* Part, FName Bone, FRotator Delta);

	/** Turns Bone (smallest turn) so that its descendant Child points at WorldTarget. */
	UFUNCTION(BlueprintCallable, Category = "Figure")
	bool AimBone(FName Bone, FName Child, FVector WorldTarget);

	/** Two-bone IK: Upper/Lower/End (e.g. upperarm_r, lowerarm_r, hand_r) so End reaches WorldTarget, the middle
	 *  joint bending toward WorldPole. */
	UFUNCTION(BlueprintCallable, Category = "Figure")
	bool ReachIK(FName Upper, FName Lower, FName End, FVector WorldTarget, FVector WorldPole);

	/** Bends a bone chain of a posable part (scarf tail) through world points: bone i points at Points[i]. */
	UFUNCTION(BlueprintCallable, Category = "Figure")
	static bool AimPartChain(UPoseableMeshComponent* Part, const TArray<FName>& Bones, const TArray<FVector>& Points);

	/** World location of a bone / socket of the body (to place props in a hand). */
	UFUNCTION(BlueprintCallable, Category = "Figure")
	FVector BoneLocation(FName Bone) const;

	/** The current pose as bone-local transforms (one per bone of the body, in skeleton order) - for baking poses
	    designed here into animation sequences (Tools/make_catch_anims.py) */
	UFUNCTION(BlueprintCallable, Category = "Figure")
	TArray<FTransform> GetLocalPose() const { return Local; }

	UFUNCTION(BlueprintCallable, Category = "Figure")
	TArray<FName> GetBoneNames() const;

private:
	void ApplyLocal();
	void ComputeSpace(TArray<FTransform>& Space) const;

	TArray<FTransform> Local;
};
