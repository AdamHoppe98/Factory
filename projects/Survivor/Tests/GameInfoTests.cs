using NUnit.Framework;
using Survivor.Core;

namespace Survivor.Tests
{
    public class GameInfoTests
    {
        [Test]
        public void StartMessageNamesTheGame()
        {
            Assert.That(GameInfo.StartMessage(), Is.EqualTo("Survivor started"));
        }
    }
}
