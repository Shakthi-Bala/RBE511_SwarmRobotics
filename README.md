# RBE511 Swarm Intelligence

My homework for RBE511 (Swarm Intelligence) at WPI, Fall 2026, taught by Prof. Carlo Pinciroli.

Each `hw_N` folder has the problem statement, my code and the files I submitted.

| HW | Topic | Tools |
|----|-------|-------|
| [hw_0](hw_0) | Math review (geometry, probability, plotting) | Python |
| [hw_1](hw_1) | Graphs and clustering coefficient | written |
| [hw_2](hw_2) | Schelling segregation model | Python |
| [hw_3](hw_3) | Game theory | written |
| [hw_4](hw_4) | Traffic equilibrium | written |
| [hw_5](hw_5) | First-mover advantage in preferential attachment | Python |
| [hw_6](hw_6) | Ant System and MAX-MIN Ant System on TSP (eil51) | Python |
| [hw_7](hw_7) | Firefly-style synchronization | ARGoS, Buzz |
| [hw_8](hw_8) | Quorum sensing to count the swarm | ARGoS, Buzz |
| [hw_9](hw_9) | ORCA vs. CBF collision avoidance, deadlock escape | ARGoS, Buzz, C |

[cheatsheet](cheatsheet) has my midterm cheat sheet.

## Running the code

The Python homeworks need Python 3 with numpy and matplotlib (reportlab for the generated reports). hw7 to hw9 need
[ARGoS 3](https://www.argos-sim.info/) and [Buzz](https://github.com/buzz-lang/Buzz).

For example, hw9:

```
cd hw_9/RBE511_HW9
mkdir build && cd build
cmake -DCMAKE_BUILD_TYPE=RelWithDebInfo ..
make
cd ..
bzzc hw9.bzz
argos3 -c hw9.argos
```

## Note

The problem statements and starter code belong to the course. If you are taking
RBE511, do your own work and follow the course's academic integrity policy.
