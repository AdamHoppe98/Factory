using NUnit.Framework;
using Survivor.Core;

namespace Survivor.Tests
{
    public class FacingTests
    {
        [Test]
        public void PicksDominantAxis()
        {
            Assert.That(FacingMath.From(new Vec2(-1, 0), Facing.Down), Is.EqualTo(Facing.Left));
            Assert.That(FacingMath.From(new Vec2(1, 0.5f), Facing.Down), Is.EqualTo(Facing.Right));
            Assert.That(FacingMath.From(new Vec2(0, 1), Facing.Down), Is.EqualTo(Facing.Up));
            Assert.That(FacingMath.From(new Vec2(0.2f, -1), Facing.Up), Is.EqualTo(Facing.Down));
        }

        [Test]
        public void ZeroKeepsCurrent()
        {
            Assert.That(FacingMath.From(new Vec2(0, 0), Facing.Left), Is.EqualTo(Facing.Left));
        }
    }
}
