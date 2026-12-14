using NUnit.Framework;
using Survivor.Core;

namespace Survivor.Tests
{
    public class SpawnMathTests
    {
        [Test]
        public void PointsLieOnTheEdge()
        {
            var c = new Vec2(1, 2);
            for (float t = 0; t < 1f; t += 0.037f)
            {
                var p = SpawnMath.EdgePoint(c, 8, 5, t);
                bool onX = System.Math.Abs(System.Math.Abs(p.X - 1) - 8) < 1e-3f && System.Math.Abs(p.Y - 2) <= 5.001f;
                bool onY = System.Math.Abs(System.Math.Abs(p.Y - 2) - 5) < 1e-3f && System.Math.Abs(p.X - 1) <= 8.001f;
                Assert.That(onX || onY, Is.True, "t=" + t);
            }
        }

        [Test]
        public void StartsAtTopLeft()
        {
            var p = SpawnMath.EdgePoint(new Vec2(0, 0), 8, 5, 0f);
            Assert.That(p.X, Is.EqualTo(-8f));
            Assert.That(p.Y, Is.EqualTo(5f));
        }
    }
}
