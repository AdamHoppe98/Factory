using System;

namespace Survivor.Core
{
    // Hit points that never go below 0.
    public class Health
    {
        public int Max { get; }
        public int Current { get; private set; }
        public bool IsDead => Current <= 0;

        public Health(int max)
        {
            Max = max;
            Current = max;
        }

        public void Damage(int amount)
        {
            if (amount <= 0) return;
            Current = Math.Max(0, Current - amount);
        }
    }
}
