import numpy as np
import matplotlib.pyplot as plt

e = 1
alpha = 1

#Starting with x=0 tends to singularity, so i started with x=0.8
x = np.linspace(0.8, 3, 500)

f = e * ((alpha / x) ** 12 - 2 * (alpha / x) ** 6)
g = 12 * e * (alpha / x) ** 6 * ((alpha / x) ** 6 - 1) / x

plt.figure()
plt.plot(x, f)
plt.title("f(x)")
plt.xlabel("x")
plt.ylabel("f(x)")
plt.grid(True)
plt.savefig("f_x.png")

plt.figure()
plt.plot(x, g)
plt.title("g(x) = -d/dx f(x)")
plt.xlabel("x")
plt.ylabel("g(x)")
plt.grid(True)
plt.savefig("g_x.png")

plt.show()
