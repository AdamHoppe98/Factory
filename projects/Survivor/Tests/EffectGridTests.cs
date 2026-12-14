using NUnit.Framework;
using Survivor.Core;

namespace Survivor.Tests
{
    public class EffectGridTests
    {
        [Test]
        public void FrameCounts()
        {
            Assert.That(EffectGrid.FrameCount(Effect.Bullet), Is.EqualTo(6));
            Assert.That(EffectGrid.FrameCount(Effect.Muzzle), Is.EqualTo(4));
            Assert.That(EffectGrid.FrameCount(Effect.Impact), Is.EqualTo(6));
            Assert.That(EffectGrid.FrameCount(Effect.Explosion), Is.EqualTo(8));
        }

        [Test]
        public void LoopWraps()
        {
            Assert.That(EffectGrid.LoopFrame(Effect.Bullet, 0f), Is.EqualTo(0));
            Assert.That(EffectGrid.LoopFrame(Effect.Bullet, EffectGrid.FrameSeconds * 1.5f), Is.EqualTo(1));
            Assert.That(EffectGrid.LoopFrame(Effect.Bullet, EffectGrid.FrameSeconds * 6.5f), Is.EqualTo(0));
        }

        [Test]
        public void OnceClampsAndFinishes()
        {
            float total = EffectGrid.FrameSeconds * 4;
            Assert.That(EffectGrid.IsFinished(Effect.Muzzle, total - 0.001f), Is.False);
            Assert.That(EffectGrid.IsFinished(Effect.Muzzle, total), Is.True);
            Assert.That(EffectGrid.OnceFrame(Effect.Muzzle, 10f), Is.EqualTo(3));
            Assert.That(EffectGrid.OnceFrame(Effect.Muzzle, -1f), Is.EqualTo(0));
        }

        [Test]
        public void Angle()
        {
            Assert.That(EffectGrid.AngleDegrees(new Vec2(1, 0)), Is.EqualTo(0f).Within(0.01f));
            Assert.That(EffectGrid.AngleDegrees(new Vec2(0, 1)), Is.EqualTo(90f).Within(0.01f));
            Assert.That(System.Math.Abs(EffectGrid.AngleDegrees(new Vec2(-1, 0))), Is.EqualTo(180f).Within(0.01f));
        }
    }
}
