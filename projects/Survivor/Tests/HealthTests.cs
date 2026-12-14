using NUnit.Framework;
using Survivor.Core;

namespace Survivor.Tests
{
    public class HealthTests
    {
        [Test]
        public void StartsFull()
        {
            var h = new Health(100);
            Assert.That(h.Current, Is.EqualTo(100));
            Assert.That(h.IsDead, Is.False);
        }

        [Test]
        public void TenHitsOfTenKill()
        {
            var h = new Health(100);
            for (int i = 0; i < 9; i++) h.Damage(10);
            Assert.That(h.Current, Is.EqualTo(10));
            Assert.That(h.IsDead, Is.False);
            h.Damage(10);
            Assert.That(h.Current, Is.EqualTo(0));
            Assert.That(h.IsDead, Is.True);
        }

        [Test]
        public void NeverBelowZero()
        {
            var h = new Health(15);
            h.Damage(10);
            h.Damage(10);
            Assert.That(h.Current, Is.EqualTo(0));
        }

        [Test]
        public void IgnoresNonPositiveDamage()
        {
            var h = new Health(100);
            h.Damage(-5);
            h.Damage(0);
            Assert.That(h.Current, Is.EqualTo(100));
        }
    }
}
