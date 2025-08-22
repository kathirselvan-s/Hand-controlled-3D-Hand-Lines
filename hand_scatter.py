# Requirements (install once):
#   pip install opencv-python mediapipe matplotlib numpy
import cv2
import numpy as np
import mediapipe as mp
import matplotlib
import matplotlib.pyplot as plt
plt.ion()
def get_hand_connections():
    """Returns the connections between hand landmarks to draw the hand skeleton"""
    return [
        # Thumb
        (0, 1), (1, 2), (2, 3), (3, 4),
        # Index finger
        (0, 5), (5, 6), (6, 7), (7, 8),
        # Middle finger
        (0, 9), (9, 10), (10, 11), (11, 12),
        # Ring finger
        (0, 13), (13, 14), (14, 15), (15, 16),
        # Pinky
        (0, 17), (17, 18), (18, 19), (19, 20),
        # Palm connections
        (5, 9), (9, 13), (13, 17), (17, 5)
    ]
def landmarks_to_3d(hand_landmarks, scale=1.0):
    """Convert MediaPipe hand landmarks to 3D coordinates"""
    points_3d = []
    for landmark in hand_landmarks.landmark:
        x = (landmark.x - 0.5) * scale
        y = -(landmark.y - 0.5) * scale  
        z = landmark.z * scale * 0.5
        points_3d.append([x, y, z])
    return np.array(points_3d)
current_hand_3d = np.zeros((21, 3)) 
hand_connections = get_hand_connections()
fig = plt.figure("3D Hand Lines (your hand controls this)", figsize=(10, 8))
fig.patch.set_facecolor('black')
ax = fig.add_subplot(111, projection='3d')
ax.set_facecolor('black')
ax.grid(False)
ax.set_xlabel('X', color='white')
ax.set_ylabel('Y', color='white')
ax.set_zlabel('Z', color='white')
ax.tick_params(colors='white')
ax.xaxis.pane.fill = False
ax.yaxis.pane.fill = False
ax.zaxis.pane.fill = False
ax.xaxis.pane.set_edgecolor('gray')
ax.yaxis.pane.set_edgecolor('gray')
ax.zaxis.pane.set_edgecolor('gray')
ax.xaxis.pane.set_alpha(0.1)
ax.yaxis.pane.set_alpha(0.1)
ax.zaxis.pane.set_alpha(0.1)
hand_lines = []
for connection in hand_connections:
    line, = ax.plot([], [], [], color='cyan', linewidth=3, alpha=0.8)
    hand_lines.append(line)
landmark_points = ax.scatter([], [], [], c='yellow', s=50, alpha=0.9)
ax.set_xlim(-0.5, 0.5)
ax.set_ylim(-0.5, 0.5)
ax.set_zlim(-0.3, 0.3)
ax.set_box_aspect([1,1,1])
current_elev = 20.0
current_azim = -60.0
ax.view_init(elev=current_elev, azim=current_azim)
def update_hand_visualization(hand_landmarks_3d):
    """Update the 3D hand lines based on current hand position"""
    if hand_landmarks_3d is None:
        return
    for i, (start_idx, end_idx) in enumerate(hand_connections):
        start_point = hand_landmarks_3d[start_idx]
        end_point = hand_landmarks_3d[end_idx]
        hand_lines[i].set_data_3d([start_point[0], end_point[0]],
                                  [start_point[1], end_point[1]],
                                  [start_point[2], end_point[2]])
    landmark_points._offsets3d = (hand_landmarks_3d[:, 0],
                                  hand_landmarks_3d[:, 1],
                                  hand_landmarks_3d[:, 2])
def set_zoom_from_pinch(pinch_norm_dist):
    dist = np.interp(np.clip(pinch_norm_dist, 0.02, 0.30), [0.02, 0.30], [2.0, 10.0])
    try:
        ax.dist = float(dist)
    except Exception:
        pass

mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils
mp_styles = mp.solutions.drawing_styles
hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=1,
    model_complexity=1,
    min_detection_confidence=0.6,
    min_tracking_confidence=0.6
)
cap = None
backends_to_try = [cv2.CAP_DSHOW, cv2.CAP_MSMF, cv2.CAP_ANY]
for backend in backends_to_try:
    print(f"Trying camera backend: {backend}")
    cap = cv2.VideoCapture(0, backend)
    if cap.isOpened():
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_FPS, 30)
        break
    cap.release()
if not cap or not cap.isOpened():
    print("Camera 0 failed, trying camera 1...")
    for backend in backends_to_try:
        cap = cv2.VideoCapture(1, backend)
        if cap.isOpened():
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            cap.set(cv2.CAP_PROP_FPS, 30)
            break
        cap.release()
if not cap or not cap.isOpened():
    raise RuntimeError("Could not open any webcam. Please check if camera is available and not used by another app.")
print(f"Camera opened successfully. Resolution: {int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))}x{int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))}")
import time
time.sleep(1)
print("Testing camera...")
for i in range(3):
    ret, test_frame = cap.read()
    if ret:
        print(f"Camera test {i+1}/3: OK")
        break
    else:
        print(f"Camera test {i+1}/3: Failed")
        time.sleep(0.5)
if not ret:
    cap.release()
    raise RuntimeError("Camera is not providing frames. Please check camera permissions and availability.")
smooth_x, smooth_y = None, None
alpha = 0.25  
rot_speed = 80.0  
def lm_xy_norm(landmark, image_w, image_h):
    x = float(landmark.x)
    y = float(landmark.y)
    return x, y
print("Controls:")
print(" - Your hand movements control the 3D hand wireframe in real-time")
print(" - Move your hand to see the 3D hand move exactly the same way")
print(" - Pinch (thumb+index): closer = zoom in, wider = zoom out")
print(" - Press 'q' in the webcam window to quit")
try:
    while True:
        ok, frame = cap.read()
        if not ok:
            print("Frame grab failed; exiting.")
            break
        frame = cv2.flip(frame, 1)
        h, w = frame.shape[:2]
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        result = hands.process(rgb)
        if result.multi_hand_landmarks:
            hand_landmarks = result.multi_hand_landmarks[0]
            current_hand_3d = landmarks_to_3d(hand_landmarks, scale=1.0)
            update_hand_visualization(current_hand_3d)
            idx_tip = hand_landmarks.landmark[8]
            thb_tip = hand_landmarks.landmark[4]
            ix, iy = lm_xy_norm(idx_tip, w, h)
            if smooth_x is None:
                smooth_x, smooth_y = ix, iy
            else:
                smooth_x = (1 - alpha) * smooth_x + alpha * ix
                smooth_y = (1 - alpha) * smooth_y + alpha * iy
            dx = (smooth_x - 0.5)  
            dy = (smooth_y - 0.5)  
            current_azim += dx * rot_speed * 0.02 
            current_elev += -dy * rot_speed * 0.02
            current_elev = float(np.clip(current_elev, -85, 85))
            ax.view_init(elev=current_elev, azim=current_azim)
            tx, ty = lm_xy_norm(thb_tip, w, h)
            pinch_dist = float(np.hypot(ix - tx, iy - ty))  
            set_zoom_from_pinch(pinch_dist)
            mp_draw.draw_landmarks(
                frame,
                hand_landmarks,
                mp_hands.HAND_CONNECTIONS,
                mp_styles.get_default_hand_landmarks_style(),
                mp_styles.get_default_hand_connections_style()
            )
            cv2.putText(frame, f"Index (norm): ({smooth_x:.2f}, {smooth_y:.2f})", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            cv2.putText(frame, f"Pinch dist: {pinch_dist:.3f}", (10, 55),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            cv2.putText(frame, f"View elev/azim: {current_elev:.1f}/{current_azim:.1f}", (10, 80),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        try:
            fig.canvas.draw()
            fig.canvas.flush_events()
            plt.pause(0.001)
        except Exception:
            pass
        cv2.imshow("Webcam - Hand Control ('q' to quit)", frame)
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
finally:
    cap.release()
    cv2.destroyAllWindows()
    plt.ioff()
    plt.show(block=False)
    hands.close()
    print("Closed.")

