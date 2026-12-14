using NUnit.Framework;
using Survivor.Core;

namespace Survivor.Tests
{
    public class CooldownTests
    {
        [Test]
        public void FiresEveryInterval()
        {
            var c = new Cooldown(1.5f);
            Assert.That(c.Tick(1.0f), Is.EqualTo(0));
            Assert.That(c.Tick(0.6f), Is.EqualTo(1));
            Assert.That(c.Tick(1.2f), Is.EqualTo(0));
            Assert.That(c.Tick(0.3f), Is.EqualTo(1));
        }

        [Test]
        public void LongFrameFiresMultipleTimes()
        {
            Assert.That(new Cooldown(1f).Tick(3.5f), Is.EqualTo(3));
        }
    }
}
