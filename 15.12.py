import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageDraw
import math


# === МАТЕМАТИЧЕСКИЕ КЛАССЫ ===

class Vector3:
    def __init__(self, x, y, z):
        self.x = x
        self.y = y
        self.z = z

    def __add__(self, other):
        return Vector3(self.x + other.x, self.y + other.y, self.z + other.z)

    def __sub__(self, other):
        return Vector3(self.x - other.x, self.y - other.y, self.z - other.z)

    def __mul__(self, scalar):
        return Vector3(self.x * scalar, self.y * scalar, self.z * scalar)

    def __truediv__(self, scalar):
        return Vector3(self.x / scalar, self.y / scalar, self.z / scalar)

    def tuple(self):
        return (self.x, self.y, self.z)


class Mesh:
    def __init__(self, vertices, faces):
        self.vertices = vertices  # Список Vector3
        self.faces = faces  # Список списков индексов [ [0,1,2,3], ... ]


# === АЛГОРИТМЫ ПОСТРОЕНИЯ ===

# --- 1. Поверхность Безье ---
def binomial(n, k):
    """Биномиальный коэффициент."""
    return math.factorial(n) // (math.factorial(k) * math.factorial(n - k))


def bernstein(n, i, t):
    """Полином Бернштейна."""
    return binomial(n, i) * (t ** i) * ((1 - t) ** (n - i))


def calculate_bezier_surface(control_points, steps):
    """
    Строит сетку линий для поверхности Безье.
    control_points: список списков Vector3 (4x4).
    Возвращает список линий (списков точек).
    """
    lines = []

    # Генерация точек поверхности
    surface = []
    for i in range(steps + 1):
        row = []
        u = i / steps
        for j in range(steps + 1):
            v = j / steps

            p = Vector3(0, 0, 0)
            # Двойная сумма (тензорное произведение)
            for bi in range(4):
                for bj in range(4):
                    b_u = bernstein(3, bi, u)
                    b_v = bernstein(3, bj, v)
                    pt = control_points[bi][bj]
                    p = p + (pt * (b_u * b_v))
            row.append(p)
        surface.append(row)

    # Создание линий сетки (вдоль U и вдоль V)
    for i in range(steps + 1):
        # Линии вдоль U
        line_u = [surface[i][j] for j in range(steps + 1)]
        lines.append(line_u)
        # Линии вдоль V
        line_v = [surface[j][i] for j in range(steps + 1)]
        lines.append(line_v)

    return lines, surface  # Возвращаем также матрицу точек поверхности


# --- 2. Алгоритм Ду-Сабина ---
def get_centroid(vertices, face_indices):
    sum_v = Vector3(0, 0, 0)
    for idx in face_indices:
        sum_v = sum_v + vertices[idx]
    return sum_v / len(face_indices)


def doo_sabin(mesh, iterations):
    """Реализация алгоритма Ду-Сабина."""
    current_mesh = mesh

    for _ in range(iterations):
        new_verts = []
        new_faces = []

        # Храним индексы новых вершин: (face_index, vertex_index_in_old_mesh) -> new_vert_index
        f_v_map = {}

        # 1. Генерация новых вершин
        for f_idx, face in enumerate(current_mesh.faces):
            centroid = get_centroid(current_mesh.vertices, face)
            n = len(face)

            for i in range(n):
                v_idx = face[i]
                v = current_mesh.vertices[v_idx]

                # Соседи в грани
                prev_v = current_mesh.vertices[face[(i - 1) % n]]
                next_v = current_mesh.vertices[face[(i + 1) % n]]

                # Середины ребер
                e1 = (v + prev_v) / 2
                e2 = (v + next_v) / 2

                # Формула: (V + E1 + E2 + C) / 4
                new_p = (v + e1 + e2 + centroid) / 4

                new_verts.append(new_p)
                f_v_map[(f_idx, v_idx)] = len(new_verts) - 1

        # 2. F-faces (в центре старых граней)
        for f_idx, face in enumerate(current_mesh.faces):
            new_face = []
            for v_idx in face:
                new_face.append(f_v_map[(f_idx, v_idx)])
            new_faces.append(new_face)

        # 3. E-faces (вдоль старых ребер)
        # Находим ребра и смежные грани
        edges = {}
        for f_idx, face in enumerate(current_mesh.faces):
            n = len(face)
            for i in range(n):
                u, v = face[i], face[(i + 1) % n]
                key = tuple(sorted((u, v)))
                if key not in edges: edges[key] = []
                edges[key].append(f_idx)

        for (u, v), faces_indices in edges.items():
            if len(faces_indices) == 2:
                f1, f2 = faces_indices
                # Четырехугольник, соединяющий новые точки
                p1 = f_v_map[(f1, u)]
                p2 = f_v_map[(f1, v)]
                p3 = f_v_map[(f2, v)]
                p4 = f_v_map[(f2, u)]
                new_faces.append([p1, p2, p3, p4])

        # 4. V-faces (вокруг старых вершин)
        # Находим грани вокруг каждой вершины
        vert_to_faces = {i: [] for i in range(len(current_mesh.vertices))}
        for f_idx, face in enumerate(current_mesh.faces):
            for v_idx in face:
                vert_to_faces[v_idx].append(f_idx)

        for v_idx, faces_indices in vert_to_faces.items():
            if not faces_indices: continue

            v_face = []

            for f in faces_indices:
                v_face.append(f_v_map[(f, v_idx)])

            if len(v_face) > 2:
                new_faces.append(v_face)

        current_mesh = Mesh(new_verts, new_faces)

    return current_mesh


# === GUI ПРИЛОЖЕНИЕ ===

class App:
    def __init__(self, root):
        self.root = root
        self.root.title("Лабораторная работа (Вариант 17)")
        self.root.geometry("1000x700")

        # Параметры камеры
        self.angle_x = 20
        self.angle_y = -30
        self.scale = 1.0

        # Данные
        self.mode = "Bezier"  # Bezier, DooSabin
        self.bezier_points = self.create_bezier_controls()
        self.cube = self.create_cube()

        self.setup_ui()
        self.draw()

        # Хранение данных для экспорта
        self.surface_grid = None

    def create_bezier_controls(self):
        # Создаем сетку 4x4 контрольных точек (холм)
        pts = []
        for i in range(4):
            row = []
            for j in range(4):
                # x, y - сетка, z - высота
                z = 2.0 if (1 <= i <= 2 and 1 <= j <= 2) else 0.0
                # Центрируем и масштабируем
                row.append(Vector3((i - 1.5) * 50, (j - 1.5) * 50, z * 50))
            pts.append(row)
        return pts

    def create_cube(self):
        s = 80  # Размер
        verts = [
            Vector3(-s, -s, -s), Vector3(s, -s, -s), Vector3(s, s, -s), Vector3(-s, s, -s),
            Vector3(-s, -s, s), Vector3(s, -s, s), Vector3(s, s, s), Vector3(-s, s, s)
        ]
        faces = [
            [0, 1, 2, 3], [4, 5, 6, 7],  # Низ, Верх
            [0, 1, 5, 4], [2, 3, 7, 6],  # Перед, Зад
            [0, 3, 7, 4], [1, 2, 6, 5]  # Лево, Право
        ]
        return Mesh(verts, faces)

    def setup_ui(self):
        panel = tk.Frame(self.root, bg="#eee", width=200)
        panel.pack(side=tk.LEFT, fill=tk.Y)

        tk.Label(panel, text="Задания 4, 5, 6", bg="#eee", font=("Arial", 12, "bold")).pack(pady=10)

        # Выбор режима
        self.var_mode = tk.StringVar(value="Bezier")
        tk.Radiobutton(panel, text="Поверхность Безье", variable=self.var_mode, value="Bezier",
                       command=self.update).pack(anchor="w", padx=10)
        tk.Radiobutton(panel, text="Поверхность Ду-Сабина", variable=self.var_mode, value="DooSabin",
                       command=self.update).pack(anchor="w", padx=10)

        # Слайдеры
        tk.Label(panel, text="Детализация / Итерации:", bg="#eee").pack(pady=(20, 5))
        self.slider_iter = tk.Scale(panel, from_=1, to=20, orient=tk.HORIZONTAL, command=lambda v: self.draw())
        self.slider_iter.set(10)
        self.slider_iter.pack(fill=tk.X, padx=10)

        # Управление камерой
        tk.Label(panel, text="Вращение:", bg="#eee").pack(pady=(20, 5))
        btn_frame = tk.Frame(panel, bg="#eee")
        btn_frame.pack()
        tk.Button(btn_frame, text="←", command=lambda: self.rotate(0, -10)).pack(side=tk.LEFT)
        tk.Button(btn_frame, text="↑", command=lambda: self.rotate(-10, 0)).pack(side=tk.LEFT)
        tk.Button(btn_frame, text="↓", command=lambda: self.rotate(10, 0)).pack(side=tk.LEFT)
        tk.Button(btn_frame, text="→", command=lambda: self.rotate(0, 10)).pack(side=tk.LEFT)

        # Кнопки экспорта
        export_frame = tk.LabelFrame(panel, text="Экспорт", bg="#eee")
        export_frame.pack(fill=tk.X, padx=10, pady=10)

        tk.Button(export_frame, text="Сохранить в OBJ",
                  command=self.save_as_obj, bg="#ddd").pack(fill=tk.X, pady=5)
        tk.Button(export_frame, text="Сохранить в PPM",
                  command=self.save_ppm, bg="#ddd").pack(fill=tk.X, pady=5)

        self.canvas = tk.Canvas(self.root, bg="white")
        self.canvas.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

    def rotate(self, dx, dy):
        self.angle_x += dx
        self.angle_y += dy
        self.draw()

    def update(self):
        mode = self.var_mode.get()
        if mode == "Bezier":
            self.slider_iter.config(from_=2, to=30, label="Сетка")
            self.slider_iter.set(10)
        else:
            self.slider_iter.config(from_=0, to=3, label="Итерации")
            self.slider_iter.set(0)
        self.draw()

    def project(self, v, width, height):
        # Проекция 3D -> 2D (изометрия)
        rad_x = math.radians(self.angle_x)
        rad_y = math.radians(self.angle_y)

        # Вращение Y
        x1 = v.x * math.cos(rad_y) - v.z * math.sin(rad_y)
        z1 = v.x * math.sin(rad_y) + v.z * math.cos(rad_y)

        # Вращение X
        y1 = v.y * math.cos(rad_x) - z1 * math.sin(rad_x)

        # Центрирование
        return (x1 + width / 2, y1 + height / 2)

    def draw(self, pil_draw=None, width=0, height=0):
        # Если pil_draw передан, рисуем на нем (для сохранения), иначе на canvas
        is_saving = pil_draw is not None

        if not is_saving:
            self.canvas.delete("all")
            width = self.canvas.winfo_width()
            height = self.canvas.winfo_height()
            # Костыль для первого запуска
            if width < 10: width, height = 800, 600

        mode = self.var_mode.get()
        val = int(self.slider_iter.get())

        lines_to_draw = []  # Список пар точек [(x1,y1), (x2,y2)]
        points_to_draw = []  # Список точек (x,y) для вершин

        if mode == "Bezier":
            # 1. Рисуем каркас
            for i in range(4):
                for j in range(3):
                    p1 = self.project(self.bezier_points[i][j], width, height)
                    p2 = self.project(self.bezier_points[i][j + 1], width, height)
                    lines_to_draw.append((p1, p2, "gray"))

                    p1 = self.project(self.bezier_points[j][i], width, height)
                    p2 = self.project(self.bezier_points[j + 1][i], width, height)
                    lines_to_draw.append((p1, p2, "gray"))

            # 2. Рисуем поверхность
            grid_lines, surface_grid = calculate_bezier_surface(self.bezier_points, val)
            self.surface_grid = surface_grid  # Сохраняем для экспорта

            for line in grid_lines:
                for k in range(len(line) - 1):
                    p1 = self.project(line[k], width, height)
                    p2 = self.project(line[k + 1], width, height)
                    lines_to_draw.append((p1, p2, "blue"))

        elif mode == "DooSabin":
            mesh = doo_sabin(self.cube, val)
            # Рисуем грани
            for face in mesh.faces:
                pts_2d = [self.project(mesh.vertices[idx], width, height) for idx in face]
                for k in range(len(pts_2d)):
                    lines_to_draw.append((pts_2d[k], pts_2d[(k + 1) % len(pts_2d)], "black"))
                    points_to_draw.append(pts_2d[k])

        # Отрисовка
        if is_saving:
            for p1, p2, col in lines_to_draw:
                color = (0, 0, 255) if col == "blue" else (128, 128, 128) if col == "gray" else (0, 0, 0)
                pil_draw.line([p1, p2], fill=color, width=2)
        else:
            for p1, p2, col in lines_to_draw:
                self.canvas.create_line(p1[0], p1[1], p2[0], p2[1], fill=col, width=2)
            for p in points_to_draw:
                self.canvas.create_oval(p[0] - 2, p[1] - 2, p[0] + 2, p[1] + 2, fill="red", outline="")

    def save_as_obj(self):
        """Сохранение модели в формате OBJ"""
        filename = filedialog.asksaveasfilename(
            defaultextension=".obj",
            filetypes=[("OBJ files", "*.obj"), ("All files", "*.*")]
        )

        if not filename:
            return

        try:
            mode = self.var_mode.get()
            val = int(self.slider_iter.get())

            with open(filename, 'w', encoding='utf-8') as f:
                f.write(f"# Экспорт из PolyhedronViewer\n")
                f.write(f"# Метод: {'Поверхность Безье' if mode == 'Bezier' else 'Алгоритм Ду-Сабина'}\n")
                f.write(f"# Детализация: {val}\n")
                f.write(f"# Углы вращения: X={self.angle_x}, Y={self.angle_y}\n\n")

                if mode == "Bezier":
                    # Получаем полную сетку поверхности
                    if self.surface_grid is None:
                        _, self.surface_grid = calculate_bezier_surface(self.bezier_points, val)

                    # Записываем вершины поверхности
                    f.write("# Вершины поверхности Безье\n")
                    vertex_index = 1
                    vertex_map = {}

                    # Записываем все вершины из сетки
                    for i in range(len(self.surface_grid)):
                        for j in range(len(self.surface_grid[i])):
                            vertex = self.surface_grid[i][j]
                            # Нормализуем координаты для экспорта
                            x = vertex.x / 100.0
                            y = vertex.y / 100.0
                            z = vertex.z / 100.0
                            f.write(f"v {x:.6f} {y:.6f} {z:.6f}\n")
                            vertex_map[(i, j)] = vertex_index
                            vertex_index += 1

                    # Записываем нормали (просто используем вершины как нормали для упрощения)
                    f.write("\n# Нормали вершин\n")
                    for i in range(len(self.surface_grid)):
                        for j in range(len(self.surface_grid[i])):
                            vertex = self.surface_grid[i][j]
                            length = math.sqrt(vertex.x ** 2 + vertex.y ** 2 + vertex.z ** 2)
                            if length > 0:
                                nx = vertex.x / length
                                ny = vertex.y / length
                                nz = vertex.z / length
                            else:
                                nx, ny, nz = 0, 0, 1
                            f.write(f"vn {nx:.6f} {ny:.6f} {nz:.6f}\n")

                    # Записываем грани (разбиваем на треугольники)
                    f.write("\n# Грани поверхности\n")
                    for i in range(len(self.surface_grid) - 1):
                        for j in range(len(self.surface_grid[i]) - 1):
                            # Индексы вершин для четырехугольника
                            v1 = vertex_map[(i, j)]
                            v2 = vertex_map[(i, j + 1)]
                            v3 = vertex_map[(i + 1, j + 1)]
                            v4 = vertex_map[(i + 1, j)]

                            # Нормаль для этой области (можно вычислить точнее)
                            normal_idx = (i * len(self.surface_grid[0]) + j) + 1

                            # Два треугольника
                            f.write(f"f {v1}//{normal_idx} {v2}//{normal_idx} {v3}//{normal_idx}\n")
                            f.write(f"f {v1}//{normal_idx} {v3}//{normal_idx} {v4}//{normal_idx}\n")

                    # Дополнительно сохраняем контрольные точки
                    f.write("\n# Контрольные точки\n")
                    for i in range(4):
                        for j in range(4):
                            cp = self.bezier_points[i][j]
                            x = cp.x / 100.0
                            y = cp.y / 100.0
                            z = cp.z / 100.0
                            f.write(f"# Контрольная точка ({i},{j}): v {x:.6f} {y:.6f} {z:.6f}\n")

                elif mode == "DooSabin":
                    # Получаем меш после применения алгоритма Ду-Сабина
                    mesh = doo_sabin(self.cube, val)

                    # Записываем вершины
                    f.write("# Вершины после применения алгоритма Ду-Сабина\n")
                    for vertex in mesh.vertices:
                        x = vertex.x / 100.0
                        y = vertex.y / 100.0
                        z = vertex.z / 100.0
                        f.write(f"v {x:.6f} {y:.6f} {z:.6f}\n")

                    # Записываем грани
                    f.write("\n# Грани\n")
                    for face in mesh.faces:
                        if len(face) >= 3:
                            face_str = "f " + " ".join(str(idx + 1) for idx in face)
                            f.write(face_str + "\n")

            messagebox.showinfo("Успех", f"Модель успешно сохранена в файл:\n{filename}")

        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось сохранить файл:\n{str(e)}")

    def save_ppm(self):
        filename = filedialog.asksaveasfilename(defaultextension=".ppm", filetypes=[("PPM", "*.ppm")])
        if not filename: return

        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()

        # Создаем белое изображение
        img = Image.new("RGB", (w, h), "white")
        draw = ImageDraw.Draw(img)

        # Рисуем на нем текущую сцену
        self.draw(pil_draw=draw, width=w, height=h)

        try:
            with open(filename, 'w') as f:
                f.write(f"P3\n{w} {h}\n255\n")
                pixels = img.load()
                for y in range(h):
                    row = []
                    for x in range(w):
                        r, g, b = pixels[x, y]
                        row.append(f"{r} {g} {b}")
                    f.write(" ".join(row) + "\n")
            messagebox.showinfo("Успех", "Файл сохранен в формате PPM P3!")
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))


if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    root.mainloop()