using NUnit.Framework;
using Survivor.Core;

namespace Survivor.Tests
{
    public class BurstAbilityTests
    {
        static int RunFor(BurstAbility b, float seconds, float dt = 0.01f)
        {
            int waves = 0;
            for (float t = 0; t < seconds - 1e-6f; t += dt) waves += b.Tick(dt);
            return waves;
        }

        [Test]
        public void FiresThreeWavesInOneAndHalfSeconds()
        {
            var b = new BurstAbility();
            Assert.That(b.TryStart(), Is.True);
            Assert.That(RunFor(b, 1.6f), Is.EqualTo(3));
            Assert.That(b.IsActive, Is.False);
            Assert.That(BurstAbility.WaveDamage * 3, Is.EqualTo(150));
        }

        [Test]
        public void IgnoresStartDuringCooldownAndWhileActive()
        {
            var b = new BurstAbility();
            b.TryStart();
            Assert.That(b.TryStart(), Is.False);
            RunFor(b, 1.6f);
            Assert.That(b.TryStart(), Is.False);
            RunFor(b, 9f);
            Assert.That(b.TryStart(), Is.False);
            RunFor(b, 1.2f);
            Assert.That(b.TryStart(), Is.True);
        }

        [Test]
        public void CooldownStartsWhenAbilityFinishes()
        {
            var b = new BurstAbility();
            b.TryStart();
            RunFor(b, 1.2f);
            Assert.That(b.CooldownLeft, Is.EqualTo(0));
            RunFor(b, 0.4f);
            Assert.That(b.CooldownLeft, Is.GreaterThan(9.5f));
        }

        [Test]
        public void AnimationPlaysThreeCyclesOfFourFrames()
        {
            var b = new BurstAbility();
            b.TryStart();
            var seen = new System.Collections.Generic.List<int>();
            for (int i = 0; i < 149; i++)
            {
                b.Tick(0.01f);
                int f = b.Frame();
                if (seen.Count == 0 || seen[seen.Count - 1] != f) seen.Add(f);
            }
            Assert.That(seen[0], Is.EqualTo(0));
            Assert.That(seen[seen.Count - 1], Is.EqualTo(11));
            Assert.That(seen.Count, Is.EqualTo(12));
        }

        [Test]
        public void FrameToGridCell()
        {
            Assert.That(BurstAbility.Column(7), Is.EqualTo(1));
            Assert.That(BurstAbility.RowFromTop(7), Is.EqualTo(1));
            Assert.That(BurstAbility.PixelY(0, 432), Is.EqualTo(432));
            Assert.That(BurstAbility.PixelY(1, 432), Is.EqualTo(0));
        }
    }
}
