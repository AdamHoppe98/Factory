namespace Survivor.Core
{
    // Repeating timer: Tick returns how many times it fired during dt.
    public class Cooldown
    {
        public float Interval { get; }
        float _left;

        public Cooldown(float interval)
        {
            Interval = interval;
            _left = interval;
        }

        public int Tick(float dt)
        {
            int fired = 0;
            _left -= dt;
            while (_left <= 0)
            {
                fired++;
                _left += Interval;
            }
            return fired;
        }
    }
}
