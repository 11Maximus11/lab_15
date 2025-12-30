import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageDraw
import math


class HorizonApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Лабораторная №14 (Вариант 17): Плавающий горизонт")
        self.width = 900
        self.height = 700

        # --- Интерфейс управления ---
        control_frame = tk.Frame(root, bg="#f0f0f0", pady=5)
        control_frame.pack(side=tk.TOP, fill=tk.X)

        # Задание 2а: Количество плоскостей
        tk.Label(control_frame, text="Плоскостей (Z):", bg="#f0f0f0").pack(side=tk.LEFT, padx=5)
        self.scale_planes = tk.Scale(control_frame, from_=10, to=150, orient=tk.HORIZONTAL, length=150,
                                     command=lambda v: self.request_draw())
        self.scale_planes.set(60)
        self.scale_planes.pack(side=tk.LEFT, padx=5)

        # Задание 1в: Масштаб
        tk.Label(control_frame, text="Масштаб:", bg="#f0f0f0").pack(side=tk.LEFT, padx=5)
        self.scale_zoom = tk.Scale(control_frame, from_=10, to=100, orient=tk.HORIZONTAL, length=150,
                                   command=lambda v: self.request_draw())
        self.scale_zoom.set(40)
        self.scale_zoom.pack(side=tk.LEFT, padx=5)

        # Задание 2в: Вывод горизонтов
        self.var_show_horizon = tk.BooleanVar(value=False)
        tk.Checkbutton(control_frame, text="Показать горизонты (п. 2в)", variable=self.var_show_horizon, bg="#f0f0f0",
                       command=self.request_draw).pack(side=tk.LEFT, padx=10)

        # Кнопки экспорта
        export_frame = tk.Frame(control_frame, bg="#f0f0f0")
        export_frame.pack(side=tk.RIGHT, padx=10)
        tk.Button(export_frame, text="Сохранить в OBJ", command=self.save_obj, bg="#ddd").pack(side=tk.RIGHT, padx=5)
        tk.Button(export_frame, text="Сохранить в PPM", command=self.save_ppm, bg="#ddd").pack(side=tk.RIGHT, padx=5)

        # Задание 2б: Вращение
        btn_frame = tk.Frame(root)
        btn_frame.pack(side=tk.BOTTOM, fill=tk.X)
        tk.Button(btn_frame, text="← Вращать Y", command=lambda: self.rotate(0, -5)).pack(side=tk.LEFT, expand=True,
                                                                                          fill=tk.X)
        tk.Button(btn_frame, text="Вращать Y →", command=lambda: self.rotate(0, 5)).pack(side=tk.LEFT, expand=True,
                                                                                         fill=tk.X)
        tk.Button(btn_frame, text="↑ Наклон X", command=lambda: self.rotate(-5, 0)).pack(side=tk.LEFT, expand=True,
                                                                                         fill=tk.X)
        tk.Button(btn_frame, text="↓ Наклон X", command=lambda: self.rotate(5, 0)).pack(side=tk.LEFT, expand=True,
                                                                                        fill=tk.X)

        self.canvas = tk.Canvas(root, width=self.width, height=self.height, bg="white")
        self.canvas.pack()

        # Параметры сцены
        self.angle_x = 45
        self.angle_y = 30

        # Интервалы [0, 2pi]
        self.x_min = 0
        self.x_max = 2 * math.pi
        self.z_min = 0
        self.z_max = 2 * math.pi

        self.request_draw()

    def function_var_17(self, x, z):
        term1 = math.sin((math.pi / 4 - 2 * x + 4 * z) / 2)
        term2 = math.sin(x * x)
        return -2 * term1 * term2

    def project(self, x, y, z):
        """Проекция 3D координат в 2D экранные."""
        scale = self.scale_zoom.get()
        cx, cy = self.width / 2, self.height / 2

        # Вращение вокруг Y
        rad_y = math.radians(self.angle_y)
        x1 = x * math.cos(rad_y) - z * math.sin(rad_y)
        z1 = x * math.sin(rad_y) + z * math.cos(rad_y)

        # Вращение вокруг X
        rad_x = math.radians(self.angle_x)
        y1 = y * math.cos(rad_x) - z1 * math.sin(rad_x)

        # Экранные координаты (Y инвертирован, т.к. на экране ось Y вниз)
        screen_x = cx + x1 * scale
        screen_y = cy - y1 * scale
        return screen_x, screen_y

    def request_draw(self):
        self.canvas.delete("all")
        self.draw_algorithm(self.canvas, is_saving=False)

    def get_surface_vertices_and_faces(self, steps_x=50, steps_z=50):
        """
        Генерирует вершины и грани для поверхности без учета вращения.
        Возвращает: (вершины, грани)
        - вершины: список кортежей (x, y, z)
        - грани: список кортежей индексов вершин для треугольников
        """
        vertices = []
        faces = []

        dx = (self.x_max - self.x_min) / steps_x
        dz = (self.z_max - self.z_min) / steps_z

        # Создаем сетку вершин
        for i in range(steps_z + 1):
            z = self.z_min + i * dz
            for j in range(steps_x + 1):
                x = self.x_min + j * dx
                y = self.function_var_17(x, z)
                vertices.append((x, y, z))

        # Создаем грани (каждая ячейка сетки - два треугольника)
        for i in range(steps_z):
            for j in range(steps_x):
                # Индексы вершин ячейки
                idx1 = i * (steps_x + 1) + j
                idx2 = i * (steps_x + 1) + j + 1
                idx3 = (i + 1) * (steps_x + 1) + j + 1
                idx4 = (i + 1) * (steps_x + 1) + j

                # Первый треугольник: idx1 -> idx2 -> idx3
                faces.append((idx1, idx2, idx3))
                # Второй треугольник: idx1 -> idx3 -> idx4
                faces.append((idx1, idx3, idx4))

        return vertices, faces

    def draw_algorithm(self, drawer, is_saving=False):
        """
        Основной алгоритм.
        drawer: объект для рисования (Canvas или ImageDraw).
        is_saving: флаг режима сохранения (меняет команды рисования).
        """

        horizon_up = [self.height] * self.width
        horizon_down = [0] * self.width

        corners = [
            (self.x_min, 0, self.z_min), (self.x_max, 0, self.z_min),
            (self.x_max, 0, self.z_max), (self.x_min, 0, self.z_max)
        ]

        proj_corners = [self.project(x, -3, z) for x, y, z in corners]  # Рисуем "пол" на уровне y=-3

        for i in range(4):
            p1 = proj_corners[i]
            p2 = proj_corners[(i + 1) % 4]
            if is_saving:
                drawer.line([p1, p2], fill=(200, 200, 200), width=1)
            else:
                drawer.create_line(p1, p2, fill="lightgray", width=1, dash=(4, 4))

        # Оси координат
        axis_len = 1
        origin = self.project(0, 0, 0)
        x_axis = self.project(self.x_max + axis_len, 0, 0)
        y_axis = self.project(0, 4, 0)
        z_axis = self.project(0, 0, self.z_max + axis_len)

        if is_saving:
            drawer.line([origin, x_axis], fill=(255, 0, 0), width=2)  # X - Red
            drawer.line([origin, y_axis], fill=(0, 255, 0), width=2)  # Y - Green
            drawer.line([origin, z_axis], fill=(0, 0, 255), width=2)  # Z - Blue
        else:
            drawer.create_line(origin, x_axis, fill="red", arrow=tk.LAST, width=2)
            drawer.create_text(x_axis, text="X", fill="red", anchor="nw")
            drawer.create_line(origin, y_axis, fill="green", arrow=tk.LAST, width=2)
            drawer.create_text(y_axis, text="Y", fill="green", anchor="sw")
            drawer.create_line(origin, z_axis, fill="blue", arrow=tk.LAST, width=2)
            drawer.create_text(z_axis, text="Z", fill="blue", anchor="ne")

        # --- АЛГОРИТМ ПЛАВАЮЩЕГО ГОРИЗОНТА ---
        steps_z = int(self.scale_planes.get())
        steps_x = int(self.width / 2)  # Детализация по X

        dz = (self.z_max - self.z_min) / steps_z
        dx = (self.x_max - self.x_min) / steps_x

        z = self.z_max
        while z >= self.z_min:

            prev_x, prev_y = None, None

            # Проход вдоль секущей плоскости (кривая)
            x = self.x_min
            while x <= self.x_max:
                y = self.function_var_17(x, z)
                sx, sy = self.project(x, y, z)
                sx, sy = int(sx), int(sy)

                # Отсечение по границам экрана
                if 0 <= sx < self.width:
                    # Проверка видимости
                    visible = False

                    if sy < horizon_up[sx]:
                        horizon_up[sx] = sy
                        visible = True

                    # Точка ниже нижнего горизонта?
                    if sy > horizon_down[sx]:
                        horizon_down[sx] = sy
                        visible = True

                    if visible:
                        if prev_x is not None:
                            if is_saving:
                                drawer.line([(prev_x, prev_y), (sx, sy)], fill=(0, 0, 0), width=1)
                            else:
                                drawer.create_line(prev_x, prev_y, sx, sy, fill="black")

                prev_x, prev_y = sx, sy
                x += dx
            z -= dz

        # Задание 2в: Вывод горизонтов
        if self.var_show_horizon.get() or is_saving:
            points_up = []
            points_down = []
            for x in range(self.width):
                h_up = horizon_up[x]
                h_down = horizon_down[x]

                # Фильтруем значения по умолчанию
                if h_up != self.height:
                    points_up.append((x, h_up))
                if h_down != 0:
                    points_down.append((x, h_down))

            if is_saving:
                drawer.point(points_up, fill=(255, 0, 255))  # Magenta
                drawer.point(points_down, fill=(0, 255, 255))  # Cyan
            else:
                if self.var_show_horizon.get():
                    # Рисуем как линии для скорости
                    if len(points_up) > 1:
                        drawer.create_line(points_up, fill="magenta", width=2, tag="horizon")
                    if len(points_down) > 1:
                        drawer.create_line(points_down, fill="cyan", width=2, tag="horizon")

    def rotate(self, dx, dy):
        self.angle_x += dx
        self.angle_y += dy
        self.request_draw()

    def save_obj(self):
        """Сохраняет поверхность в формате OBJ"""
        filename = filedialog.asksaveasfilename(
            defaultextension=".obj",
            filetypes=[("OBJ files", "*.obj"), ("All files", "*.*")],
            title="Сохранить поверхность в OBJ"
        )

        if not filename:
            return

        try:
            # Получаем параметры для экспорта
            steps_z = min(100, max(10, int(self.scale_planes.get() * 0.8)))
            steps_x = min(100, max(10, int(self.width / 15)))

            # Генерируем вершины и грани
            vertices, faces = self.get_surface_vertices_and_faces(steps_x, steps_z)

            # Сохраняем в OBJ
            with open(filename, 'w', encoding='utf-8') as f:
                f.write("# Экспорт поверхности методом плавающего горизонта\n")
                f.write(f"# Лабораторная работа №14 (Вариант 17)\n")
                f.write("# Функция: -2 * sin((pi/4 - 2x + 4z)/2) * sin(x^2)\n")
                f.write(f"# Диапазон X: [{self.x_min:.2f}, {self.x_max:.2f}]\n")
                f.write(f"# Диапазон Z: [{self.z_min:.2f}, {self.z_max:.2f}]\n")
                f.write(f"# Детализация: {steps_x}x{steps_z} узлов\n")
                f.write(f"# Количество вершин: {len(vertices)}\n")
                f.write(f"# Количество граней: {len(faces)}\n\n")

                # Записываем вершины
                f.write("# Вершины\n")
                for vertex in vertices:
                    x, y, z = vertex
                    # Нормализуем координаты для удобства в 3D-редакторах
                    f.write(f"v {x:.6f} {y:.6f} {z:.6f}\n")

                f.write("\n# Нормали вершин (упрощенные)\n")
                for vertex in vertices:
                    x, y, z = vertex
                    # Простая эвристика для нормалей
                    nx = -0.1 * math.cos(x) * math.cos(z)
                    ny = 1.0
                    nz = -0.1 * math.sin(x) * math.sin(z)
                    length = math.sqrt(nx * nx + ny * ny + nz * nz)
                    if length > 0:
                        nx, ny, nz = nx / length, ny / length, nz / length
                    f.write(f"vn {nx:.6f} {ny:.6f} {nz:.6f}\n")

                f.write("\n# Грани\n")
                for face in faces:
                    v1, v2, v3 = face
                    # OBJ индексы начинаются с 1, а не с 0
                    # Формат: f v1//vn1 v2//vn2 v3//vn3
                    f.write(f"f {v1 + 1}//{v1 + 1} {v2 + 1}//{v2 + 1} {v3 + 1}//{v3 + 1}\n")

                f.write("\n# Группа для всей поверхности\n")
                f.write("g Surface_Var17\n")

            messagebox.showinfo("Успех", f"Поверхность успешно сохранена в файл:\n{filename}")
            self.root.update()

        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось сохранить файл OBJ:\n{str(e)}")

    def save_ppm(self):
        filename = filedialog.asksaveasfilename(defaultextension=".ppm", filetypes=[("PPM", "*.ppm")])
        if not filename: return

        # Создаем изображение в памяти
        img = Image.new("RGB", (self.width, self.height), "white")
        draw = ImageDraw.Draw(img)

        # Рисуем на нем
        self.draw_algorithm(draw, is_saving=True)

        # Сохраняем в P3
        try:
            with open(filename, 'w') as f:
                f.write(f"P3\n{self.width} {self.height}\n255\n")
                pixels = img.load()
                for y in range(self.height):
                    row = []
                    for x in range(self.width):
                        r, g, b = pixels[x, y]
                        row.append(f"{r} {g} {b}")
                    f.write(" ".join(row) + "\n")
            messagebox.showinfo("Успех", "Файл успешно сохранен в формате PPM P3!")
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))


if __name__ == "__main__":
    root = tk.Tk()
    app = HorizonApp(root)
    root.mainloop()