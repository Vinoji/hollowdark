// Hollowlight - shared UI look: the menu serif (Crimson Text) and the red glow used on hints and the end card.

#pragma once

#include "CoreMinimal.h"
#include "Fonts/SlateFontInfo.h"

class UTextBlock;
class UImage;
class UWidgetTree;

namespace HollowUI
{
	/** Crimson Text (Regular / SemiBold); falls back to the engine font if the font faces are missing */
	FSlateFontInfo Serif(int32 Size, bool bBold = false, int32 Spacing = 0);

	/** Permanent Marker - the brush lettering of the title logo (comic captions, names, sound words) */
	FSlateFontInfo Comic(int32 Size, int32 Spacing = 0);

	/** A soft red edge around the letters and a dark drop shadow */
	void RedEdge(UTextBlock* Text);

	/** An image widget showing a /Game texture at the given size */
	UImage* NewImage(UWidgetTree* Tree, const TCHAR* Path, const FVector2D& Size);
}
