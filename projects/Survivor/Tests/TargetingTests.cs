using NUnit.Framework;
using Survivor.Core;

namespace Survivor.Tests
{
    public class TargetingTests
    {
        [Test]
        public void FindsNearest()
        {
            var pts = new[] { new Vec2(5, 0), new Vec2(1, 1), new Vec2(-3, 0) };
            Assert.That(Targeting.NearestIndex(new Vec2(0, 0), pts), Is.EqualTo(1));
        }

        [Test]
        public void EmptyGivesMinusOne()
        {
            Assert.That(Targeting.NearestIndex(new Vec2(0, 0), new Vec2[0]), Is.EqualTo(-1));
        }

        [Test]
        public void HitUsesRadius()
        {
            Assert.That(Targeting.Hit(new Vec2(0, 0), new Vec2(0.3f, 0), 0.5f), Is.True);
            Assert.That(Targeting.Hit(new Vec2(0, 0), new Vec2(0.6f, 0), 0.5f), Is.False);
        }
    }
}
