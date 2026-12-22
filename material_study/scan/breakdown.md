# What the modelled tracker material is made of

Made by `fcc/fcc_breakdown.py`, theta = 90 +- 3 deg, % X0, k4geo of 2026-12-22. Without the beam pipe.

## IDEA

| % X0 | vertex detector | drift chamber | silicon wrapper | tracker | share |
|---|---|---|---|---|---|
| sensors and chips | 0.32 | 0.00 | 0.10 | 0.42 | 9 % |
| gas and wires | 0.00 | 0.26 | 0.00 | 0.26 | 6 % |
| support structure | 1.01 | 1.07 | 0.78 | 2.86 | 62 % |
| cables on the stave | 0.41 | 0.00 | 0.36 | 0.76 | 17 % |
| cooling on the stave | 0.13 | 0.00 | 0.06 | 0.19 | 4 % |
| air | 0.10 | 0.00 | 0.01 | 0.11 | 2 % |
| **total** | 1.97 | 1.33 | 1.31 | 4.60 | 100 % |

## ALLEGRO

| % X0 | vertex detector | drift chamber | silicon wrapper | tracker | share |
|---|---|---|---|---|---|
| sensors and chips | 0.32 | 0.00 | 0.06 | 0.39 | 9 % |
| gas and wires | 0.00 | 0.26 | 0.00 | 0.26 | 6 % |
| support structure | 1.01 | 1.07 | 0.73 | 2.82 | 65 % |
| cables on the stave | 0.41 | 0.00 | 0.20 | 0.60 | 14 % |
| cooling on the stave | 0.13 | 0.00 | 0.03 | 0.16 | 4 % |
| air | 0.10 | 0.00 | 0.01 | 0.11 | 3 % |
| **total** | 1.97 | 1.33 | 1.04 | 4.34 | 100 % |

## IDEA vertex detector, place by place

| place | sensors and chips | support structure | cables on the stave | cooling on the stave | air | total |
|---|---|---|---|---|---|---|
| inner layer 1 | 0.064 | 0.136 | 0.067 | 0.000 | 0.001 | 0.269 |
| inner layer 2 | 0.066 | 0.154 | 0.065 | 0.000 | 0.002 | 0.288 |
| inner layer 3 | 0.073 | 0.224 | 0.068 | 0.000 | 0.005 | 0.370 |
| tube at 5 cm | 0.000 | 0.064 | 0.000 | 0.000 | 0.002 | 0.065 |
| outer layer 1 | 0.062 | 0.223 | 0.107 | 0.068 | 0.080 | 0.540 |
| outer layer 2 | 0.058 | 0.205 | 0.098 | 0.063 | 0.011 | 0.435 |

## Fast-simulation card against the k4geo model (IDEA)

|  | card | k4geo | card / k4geo |
|---|---|---|---|
| inner vertex layers | 0.90 | 0.93 | 0.97 |
| outer vertex layers | 1.00 | 0.98 | 1.03 |
| drift chamber inner wall | 0.08 | 0.06 | 1.40 |
| drift chamber gas and wires | 0.29 | 0.26 | 1.11 |
| drift chamber outer wall | 1.20 | 1.01 | 1.18 |
| silicon wrapper | 1.00 | 1.31 | 0.77 |
