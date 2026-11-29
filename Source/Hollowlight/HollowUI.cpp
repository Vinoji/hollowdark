// Hollowlight - shared UI look (see header)

#include "HollowUI.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Image.h"
#include "Components/TextBlock.h"
#include "Engine/FontFace.h"
#include "Engine/Texture2D.h"
#include "Fonts/CompositeFont.h"
#include "Styling/CoreStyle.h"

namespace HollowUI
{
	static TSharedPtr<const FCompositeFont> SerifFont()
	{
		static TSharedPtr<FCompositeFont> Font;
		if (!Font.IsValid())
		{
			UFontFace* Regular = LoadObject<UFontFace>(nullptr, TEXT("/Game/UI/Fonts/FF_CrimsonText_Regular.FF_CrimsonText_Regular"));
			UFontFace* Bold = LoadObject<UFontFace>(nullptr, TEXT("/Game/UI/Fonts/FF_CrimsonText_SemiBold.FF_CrimsonText_SemiBold"));
			if (!Regular || !Bold)
			{
				return nullptr;
			}
			Regular->AddToRoot();
			Bold->AddToRoot();
			Font = MakeShared<FCompositeFont>();
			FTypefaceEntry& R = Font->DefaultTypeface.Fonts.AddDefaulted_GetRef();
			R.Name = TEXT("Regular");
			R.Font = FFontData(Regular);
			FTypefaceEntry& B = Font->DefaultTypeface.Fonts.AddDefaulted_GetRef();
			B.Name = TEXT("Bold");
			B.Font = FFontData(Bold);
		}
		return Font;
	}

	FSlateFontInfo Serif(int32 Size, bool bBold, int32 Spacing)
	{
		FSlateFontInfo Font;
		if (TSharedPtr<const FCompositeFont> F = SerifFont())
		{
			Font = FSlateFontInfo(F, Size, bBold ? FName(TEXT("Bold")) : FName(TEXT("Regular")));
		}
		else
		{
			Font = FCoreStyle::GetDefaultFontStyle(bBold ? "Bold" : "Regular", Size);
		}
		Font.Size = Size;
		Font.LetterSpacing = Spacing;
		return Font;
	}

	FSlateFontInfo Comic(int32 Size, int32 Spacing)
	{
		static TSharedPtr<FCompositeFont> Font;
		if (!Font.IsValid())
		{
			if (UFontFace* Face = LoadObject<UFontFace>(nullptr, TEXT("/Game/UI/Fonts/FF_PermanentMarker.FF_PermanentMarker")))
			{
				Face->AddToRoot();
				Font = MakeShared<FCompositeFont>();
				FTypefaceEntry& R = Font->DefaultTypeface.Fonts.AddDefaulted_GetRef();
				R.Name = TEXT("Regular");
				R.Font = FFontData(Face);
			}
		}
		if (!Font.IsValid())
		{
			return Serif(Size, true, Spacing);
		}
		FSlateFontInfo Info(Font, Size, FName(TEXT("Regular")));
		Info.Size = Size;
		Info.LetterSpacing = Spacing;
		return Info;
	}

	void RedEdge(UTextBlock* Text)
	{
		FSlateFontInfo Font = Text->GetFont();
		Font.OutlineSettings.OutlineSize = Font.Size >= 24 ? 2 : 1;
		Font.OutlineSettings.OutlineColor = FLinearColor(0.02f, 0.04f, 0.1f, 0.6f);   // a soft navy edge: clean white cinematic text, no red glow
		Font.OutlineSettings.bSeparateFillAlpha = true;
		Text->SetFont(Font);
		Text->SetShadowOffset(FVector2D(1.0f, 2.0f));
		Text->SetShadowColorAndOpacity(FLinearColor(0.0f, 0.0f, 0.02f, 0.8f));
	}

	UImage* NewImage(UWidgetTree* Tree, const TCHAR* Path, const FVector2D& Size)
	{
		UImage* I = Tree->ConstructWidget<UImage>(UImage::StaticClass());
		if (UTexture2D* Tex = LoadObject<UTexture2D>(nullptr, Path))
		{
			FSlateBrush Brush;
			Brush.SetResourceObject(Tex);
			Brush.ImageSize = Size;
			Brush.DrawAs = ESlateBrushDrawType::Image;
			I->SetBrush(Brush);
		}
		return I;
	}
}
