#define EXAMPLE __attribute__((noinline))

EXAMPLE float i386_x87_id_f(float x)
{ return x; }
EXAMPLE float i386_x87_neg_f(float x)
{ return -x; }
EXAMPLE float i386_x87_add_f(float x, float y)
{ return x + y; }
EXAMPLE float i386_x87_mul_f(float x, float y)
{ return x * y; }
EXAMPLE float i386_x87_mix_f(float single, int left, double wide, int right)
{ return single + (float)left + (float)wide + (float)right; }
EXAMPLE double i386_x87_id_d(double x)
{ return x; }
EXAMPLE double i386_x87_neg_d(double x)
{ return -x; }
EXAMPLE double i386_x87_add_d(double x, double y)
{ return x + y; }
EXAMPLE double i386_x87_mul_d(double x, double y)
{ return x * y; }
EXAMPLE double i386_x87_mix_d(double wide, int left, float single, int right)
{ return wide + (double)left + (double)single + (double)right; }
