import tkinter as tk
import math
from tkinter import filedialog, messagebox


class PolyhedronViewer:
    def __init__(self, root):
        self.root = root
        self.root.title("Проективные преобразования - многогранники")
        self.root.geometry("1240x780")

        self.vertices = []
        self.edges = []
        self.faces = []  # Новые грани для OBJ экспорта

        self.rotation_x = 0
        self.rotation_y = 0
        self.rotation_z = 0

        self.center_x = 400
        self.center_y = 300
        self.scale = 150

        self.orthographic = True
        self.current_polyhedron = "hexahedron"  # По умолчанию выбираем гексаэдр

        self.create_widgets()
        self.change_polyhedron()
        self.draw_polyhedron()

        self.canvas.bind("<B1-Motion>", self.on_mouse_drag)
        self.canvas.bind("<Button-1>", self.on_mouse_click)

    def normalize_vertex(self, vertex):
        x, y, z = vertex
        length = math.sqrt(x * x + y * y + z * z)
        return (x / length, y / length, z / length)

    def distance(self, v1, v2):
        x1, y1, z1 = v1
        x2, y2, z2 = v2
        return math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2 + (z2 - z1) ** 2)

    def create_hexahedron(self):
        # Вершины куба (гексаэдра)
        self.vertices = [
            (1, 1, 1), (1, 1, -1), (1, -1, 1), (1, -1, -1),
            (-1, 1, 1), (-1, 1, -1), (-1, -1, 1), (-1, -1, -1)
        ]
        self.vertices = [self.normalize_vertex(v) for v in self.vertices]

        # Ребра куба
        self.edges = [
            (0, 1), (0, 2), (0, 4),
            (1, 3), (1, 5),
            (2, 3), (2, 6),
            (3, 7),
            (4, 5), (4, 6),
            (5, 7),
            (6, 7)
        ]

        # Грани куба (разбиты на треугольники для OBJ)
        self.faces = [
            # Передняя грань (z=1)
            (0, 4, 6), (0, 6, 2),
            # Задняя грань (z=-1)
            (1, 3, 7), (1, 7, 5),
            # Левая грань (x=-1)
            (4, 5, 7), (4, 7, 6),
            # Правая грань (x=1)
            (0, 2, 3), (0, 3, 1),
            # Верхняя грань (y=1)
            (0, 1, 5), (0, 5, 4),
            # Нижняя грань (y=-1)
            (2, 6, 7), (2, 7, 3)
        ]

    def create_octahedron(self):
        # Вершины октаэдра
        self.vertices = [
            (1, 0, 0), (-1, 0, 0),
            (0, 1, 0), (0, -1, 0),
            (0, 0, 1), (0, 0, -1)
        ]
        self.vertices = [self.normalize_vertex(v) for v in self.vertices]

        # Ребра октаэдра
        self.edges = [
            (0, 2), (0, 3), (0, 4), (0, 5),
            (1, 2), (1, 3), (1, 4), (1, 5),
            (2, 4), (2, 5),
            (3, 4), (3, 5)
        ]

        # Грани октаэдра
        self.faces = [
            (0, 2, 4), (0, 4, 3), (0, 3, 5), (0, 5, 2),
            (1, 2, 5), (1, 5, 3), (1, 3, 4), (1, 4, 2)
        ]

    def rotate_vertex(self, vertex, rx, ry, rz):
        x, y, z = vertex

        # Вращение вокруг X
        y_rot = y * math.cos(rx) - z * math.sin(rx)
        z_rot = y * math.sin(rx) + z * math.cos(rx)
        y, z = y_rot, z_rot

        # Вращение вокруг Y
        x_rot = x * math.cos(ry) + z * math.sin(ry)
        z_rot = -x * math.sin(ry) + z * math.cos(ry)
        x, z = x_rot, z_rot

        # Вращение вокруг Z
        x_rot = x * math.cos(rz) - y * math.sin(rz)
        y_rot = x * math.sin(rz) + y * math.cos(rz)
        x, y = x_rot, y_rot

        return (x, y, z)

    def project_vertex(self, vertex):
        x, y, z = vertex

        if self.orthographic:
            x_proj = x
            y_proj = y
        else:
            distance = 3
            factor = distance / (distance - z)
            x_proj = x * factor
            y_proj = y * factor

        screen_x = self.center_x + x_proj * self.scale
        screen_y = self.center_y - y_proj * self.scale

        return (screen_x, screen_y)

    def create_widgets(self):
        control_frame = tk.Frame(self.root)
        control_frame.pack(side=tk.TOP, fill=tk.X, padx=10, pady=5)

        # Выбор проекции
        projection_frame = tk.Frame(control_frame)
        projection_frame.pack(side=tk.LEFT, padx=10)

        self.projection_var = tk.BooleanVar(value=self.orthographic)
        tk.Label(projection_frame, text="Тип проекции:").pack(side=tk.LEFT)
        tk.Radiobutton(projection_frame, text="Ортогональная", variable=self.projection_var,
                       value=True, command=self.toggle_projection).pack(side=tk.LEFT, padx=5)
        tk.Radiobutton(projection_frame, text="Центральная", variable=self.projection_var,
                       value=False, command=self.toggle_projection).pack(side=tk.LEFT, padx=5)

        # Выбор многогранника
        polyhedron_frame = tk.Frame(control_frame)
        polyhedron_frame.pack(side=tk.LEFT, padx=10)

        self.polyhedron_var = tk.StringVar(value=self.current_polyhedron)
        tk.Label(polyhedron_frame, text="Многогранник:").pack(side=tk.LEFT)
        tk.Radiobutton(polyhedron_frame, text="Гексаэдр", variable=self.polyhedron_var,
                       value="hexahedron", command=self.change_polyhedron).pack(side=tk.LEFT, padx=5)
        tk.Radiobutton(polyhedron_frame, text="Октаэдр", variable=self.polyhedron_var,
                       value="octahedron", command=self.change_polyhedron).pack(side=tk.LEFT, padx=5)

        # Кнопки управления
        button_frame = tk.Frame(control_frame)
        button_frame.pack(side=tk.RIGHT, padx=10)

        tk.Button(button_frame, text="Сбросить вращение",
                  command=self.reset_rotation).pack(side=tk.LEFT, padx=5)
        tk.Button(button_frame, text="Сохранить в OBJ",
                  command=self.save_to_obj).pack(side=tk.LEFT, padx=5)

        self.canvas = tk.Canvas(self.root, width=800, height=500, bg="white")
        self.canvas.pack(side=tk.BOTTOM, fill=tk.BOTH, expand=True)

    def toggle_projection(self):
        self.orthographic = self.projection_var.get()
        self.draw_polyhedron()

    def change_polyhedron(self):
        self.current_polyhedron = self.polyhedron_var.get()
        if self.current_polyhedron == "hexahedron":
            self.create_hexahedron()
        elif self.current_polyhedron == "octahedron":
            self.create_octahedron()
        self.draw_polyhedron()

    def reset_rotation(self):
        """Сбросить углы вращения до нуля"""
        self.rotation_x = 0
        self.rotation_y = 0
        self.rotation_z = 0
        self.draw_polyhedron()

    def get_rotated_vertices(self):
        """Получить вершины после применения текущего вращения"""
        rotated_vertices = []
        for vertex in self.vertices:
            rotated = self.rotate_vertex(vertex, self.rotation_x, self.rotation_y, self.rotation_z)
            rotated_vertices.append(rotated)
        return rotated_vertices

    def save_to_obj(self):
        """Сохранить текущее состояние многогранника в OBJ файл"""
        try:
            # Диалог сохранения файла
            file_path = filedialog.asksaveasfilename(
                defaultextension=".obj",
                filetypes=[("OBJ files", "*.obj"), ("All files", "*.*")],
                title="Сохранить многогранник в OBJ"
            )

            if not file_path:
                return

            # Получаем повернутые вершины
            rotated_vertices = self.get_rotated_vertices()
            # Масштаб для экспорта (чтобы модель была удобного размера)
            scale_factor = 2.0

            with open(file_path, 'w', encoding='utf-8') as f:
                f.write("# Экспортировано из PolyhedronViewer\n")
                f.write(f"# Многогранник: {self.current_polyhedron}\n")
                f.write(f"# Проекция: {'Ортогональная' if self.orthographic else 'Центральная'}\n")
                f.write(
                    f"# Углы вращения: X={self.rotation_x:.2f}, Y={self.rotation_y:.2f}, Z={self.rotation_z:.2f}\n\n")

                # Записываем вершины
                f.write("# Вершины\n")
                for vertex in rotated_vertices:
                    x, y, z = vertex
                    f.write(f"v {x * scale_factor:.6f} {y * scale_factor:.6f} {z * scale_factor:.6f}\n")

                # Записываем нормали вершин (совпадают с координатами для единичной сферы)
                f.write("\n# Нормали вершин\n")
                for vertex in rotated_vertices:
                    x, y, z = vertex
                    f.write(f"vn {x:.6f} {y:.6f} {z:.6f}\n")

                # Записываем грани
                f.write("\n# Грани\n")
                for face in self.faces:
                    # OBJ индексы начинаются с 1
                    v1, v2, v3 = [i + 1 for i in face]
                    f.write(f"f {v1}//{v1} {v2}//{v2} {v3}//{v3}\n")

                f.write(f"\n# Всего вершин: {len(rotated_vertices)}\n")
                f.write(f"# Всего граней: {len(self.faces)}\n")

            messagebox.showinfo("Успех", f"Многогранник успешно сохранен в файл:\n{file_path}")

        except Exception as e:
            messagebox.showerror("Ошибка сохранения", f"Не удалось сохранить файл:\n{str(e)}")

    def on_mouse_click(self, event):
        self.last_mouse_x = event.x
        self.last_mouse_y = event.y

    def on_mouse_drag(self, event):
        dx = event.x - self.last_mouse_x
        dy = event.y - self.last_mouse_y

        self.rotation_y += dx * 0.01
        self.rotation_x += dy * 0.01

        self.last_mouse_x = event.x
        self.last_mouse_y = event.y

        self.draw_polyhedron()

    def draw_polyhedron(self):
        self.canvas.delete("all")

        rotated_vertices = []
        projected_vertices = []

        for vertex in self.vertices:
            rotated = self.rotate_vertex(vertex, self.rotation_x, self.rotation_y, self.rotation_z)
            projected = self.project_vertex(rotated)
            rotated_vertices.append(rotated)
            projected_vertices.append(projected)

        # Рисуем ребра фиолетовым цветом
        for edge in self.edges:
            i, j = edge
            x1, y1 = projected_vertices[i]
            x2, y2 = projected_vertices[j]

            self.canvas.create_line(x1, y1, x2, y2, fill="purple", width=2)

        # Рисуем вершины зеленым цветом
        for x, y in projected_vertices:
            self.canvas.create_oval(x - 4, y - 4, x + 4, y + 4, fill="green", outline="darkgreen")

        # Информационная надпись
        proj_type = "Ортогональная" if self.orthographic else "Центральная"
        polyhedron_names = {
            "hexahedron": "Гексаэдр",
            "octahedron": "Октаэдр"
        }
        current_name = polyhedron_names[self.current_polyhedron]
        info_text = f"Проекция: {proj_type} | Фигура: {current_name} | Используйте мышь для вращения"
        self.canvas.create_text(10, 10, text=info_text, anchor=tk.NW, fill="black", font=("Arial", 10))

        # Добавляем информацию о вращении
        rot_text = f"Вращение: X={self.rotation_x:.2f}, Y={self.rotation_y:.2f}, Z={self.rotation_z:.2f}"
        self.canvas.create_text(10, 30, text=rot_text, anchor=tk.NW, fill="black", font=("Arial", 10))


def main():
    root = tk.Tk()
    app = PolyhedronViewer(root)
    root.mainloop()


if __name__ == "__main__":
    main()