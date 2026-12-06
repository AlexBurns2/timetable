"""written by fit5.py: the camera that took the photo and the head's pose (head mm about LM_CENTRE, scaled by SCALE, -> OpenCV camera mm)"""
F_PX = 8333.333
R_HEAD = [[0.977906, 0.147492, -0.14814], [0.095183, -0.945091, -0.312638], [-0.186117, 0.29163, -0.93825]]
T_HEAD = [-9.087, -70.9, 330.407]
SCALE = [0.9542, 0.8929, 1.12]
LM_CENTRE = [1463.158, 743.363, 144.468]
