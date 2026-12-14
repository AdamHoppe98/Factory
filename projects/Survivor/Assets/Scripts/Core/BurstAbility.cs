namespace Survivor.Core
{
    // Burst ability: 3 waves of a bullet ring in 1.5 s, then a 10 s cooldown that starts when it finishes.
    // Animation: 12 frames played 3 times (4 frames per cycle) over the duration.
    public class BurstAbility
    {
        public const float Duration = 1.5f;
        public const int Waves = 3;
        public const float CooldownSeconds = 10f;
        public const int WaveDamage = 50; // 3x a normal hit, 150 over the 3 waves
        public const int Frames = 12;
        public const int FramesPerCycle = 4;
        public const int FramesPerRow = 6;
        public const int Rows = 2;
        public const float WaveRadius = 3f;

        public const float CycleSeconds = Duration / Waves;
        const float WaveAt = CycleSeconds * 0.5f; // the ring has grown by mid-cycle

        float _elapsed;
        float _cooldownLeft;
        int _wavesFired;

        public bool IsActive { get; private set; }
        public float CooldownLeft => _cooldownLeft;
        public bool CanStart => !IsActive && _cooldownLeft <= 0;
        public bool JustFinished { get; private set; } // true for the Tick in which the ability ended

        // Starts the ability if it is ready. Does nothing while active or cooling down.
        public bool TryStart()
        {
            if (!CanStart) return false;
            IsActive = true;
            _elapsed = 0;
            _wavesFired = 0;
            return true;
        }

        // Advances time. Returns how many waves fired during dt.
        public int Tick(float dt)
        {
            JustFinished = false;
            if (!IsActive)
            {
                if (_cooldownLeft > 0) _cooldownLeft = System.Math.Max(0, _cooldownLeft - dt);
                return 0;
            }
            _elapsed += dt;
            int fired = 0;
            while (_wavesFired < Waves && _elapsed >= _wavesFired * CycleSeconds + WaveAt)
            {
                _wavesFired++;
                fired++;
            }
            if (_elapsed >= Duration)
            {
                IsActive = false;
                JustFinished = true;
                _cooldownLeft = CooldownSeconds; // cooldown starts when the ability ends
            }
            return fired;
        }

        // Frame 0..11 of the sheet (reading order) for the current time.
        public int Frame()
        {
            float t = System.Math.Min(_elapsed, Duration - 0.0001f);
            int cycle = (int)(t / CycleSeconds);
            float inCycle = t - cycle * CycleSeconds;
            int f = (int)(inCycle / CycleSeconds * FramesPerCycle);
            if (f >= FramesPerCycle) f = FramesPerCycle - 1;
            return cycle * FramesPerCycle + f;
        }

        public static int Column(int frame) => frame % FramesPerRow;
        public static int RowFromTop(int frame) => frame / FramesPerRow;
        public static int PixelY(int rowFromTop, int cellHeight) => (Rows - 1 - rowFromTop) * cellHeight;
    }
}
