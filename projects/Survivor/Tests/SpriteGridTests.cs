using NUnit.Framework;
using Survivor.Core;

namespace Survivor.Tests
{
    public class SpriteGridTests
    {
        [Test]
        public void ColumnsFollowAnimationBlocks()
        {
            Assert.That(SpriteGrid.Column(Anim.Idle, 0), Is.EqualTo(0));
            Assert.That(SpriteGrid.Column(Anim.Walk, 0), Is.EqualTo(4));
            Assert.That(SpriteGrid.Column(Anim.Walk, 3), Is.EqualTo(7));
            Assert.That(SpriteGrid.Column(Anim.Action, 2), Is.EqualTo(10));
        }

        [Test]
        public void FrameWraps()
        {
            Assert.That(SpriteGrid.Column(Anim.Idle, 5), Is.EqualTo(1));
            Assert.That(SpriteGrid.FrameAt(0f), Is.EqualTo(0));
            Assert.That(SpriteGrid.FrameAt(SpriteGrid.FrameSeconds * 5.5f), Is.EqualTo(1));
        }

        [Test]
        public void PixelYCountsFromBottom()
        {
            Assert.That(SpriteGrid.PixelY(0, 112), Is.EqualTo(336));
            Assert.That(SpriteGrid.PixelY(3, 112), Is.EqualTo(0));
            Assert.That(SpriteGrid.PixelX(11, 160), Is.EqualTo(1760));
        }
    }
}
