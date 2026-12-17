// I Can Fix Him - AI Game Jam 2026
#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "World/FixHimActing.h"
#include "FixHimGesture.generated.h"

struct FDialogueView;
class UAnimSequence;

/** Shared 30 Hz authoring clock. Playback and fades run in seconds at the game's frame rate. */
struct FGlassesGesture
{
	// Contact points on the copper wrap and index pad in the imported reference pose (cm).
	static inline const FVector Bridge{-1.032, 9.196, 162.97};
	static inline const FVector Pad{-49.726, 2.77, 80.459};

	// Hidden by default. Only a charged lock uses the live hair material.
	static inline const FName FlyawaySlot{TEXT("Wyatt_Flyaways")};

	float Frame = 0.f;
	float Weight = 0.f;
	float Release = 0.f;
	float ReleaseFrom = 0.f;
	bool bPlaying = false;
	bool bQuiet = false;
	FString Node;
	int32 Line = INDEX_NONE;

	void Show(const FDialogueView& View);
	bool Advance(float Seconds);
	float Slip() const;
	float BodyFrame() const;
	float BodyWeight() const;
	void ApplyCurlPose(USkeletalMeshComponent& Mesh) const;
	float Pulse(float Start, float Peak, float Hold, float End) const;
};

/** Absolute body acting layered over the current dialogue posture. */
struct FEncounterGesture
{
	enum class EClip : uint8 { None, Arrive, Sleeve, Depart, Farewell };
	EClip Clip = EClip::None;
	float Frame = 0.f;
	float Release = -1.f;
	static constexpr float Fade = 15.f;
	static constexpr float Lead = 5.f;
	static constexpr float End = 63.f;
	static constexpr float ArrivalTime = (Lead + End) / 30.f;

	void Start(EClip Which, float Delay = 0.f);
	void Advance(float Seconds);
	float Weight() const;
	bool Leaving() const { return Clip == EClip::Depart || Clip == EClip::Farewell; }
};

/** Dialogue idle, authored gestures and full-body encounter sequences. */
UCLASS(Transient)
class UFixHimGesture : public UAnimInstance
{
	GENERATED_BODY()
public:
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> Idle;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> Push;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> QuietPush;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> Arrive;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> Depart;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> Farewell;
	UPROPERTY(Transient) TObjectPtr<UAnimSequence> Sleeve;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> SleeveFire;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> SparkArc;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> SparkTrail;
	FEncounterGesture Encounter;
	bool bWiringQuiet = false;
	bool bPlayedSleeve = false;
	UAnimSequence* ActiveClip() const;

	FGlassesGesture State;
	FDialogueActing Acting;
	float IdleTime = 0.f;
	void Step(USkeletalMeshComponent& Mesh, float Seconds);
	void Stop(USkeletalMeshComponent& Mesh);

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
};
