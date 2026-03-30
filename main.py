"""
Система учёта обучающихся.
Консольное приложение для ведения учёта студентов, предметов и успеваемости.
"""

import sqlite3
from datetime import date


class StudentDatabase:
    """Класс для работы с базой данных студентов"""

    def __init__(self, db_name="students.db"):
        """Инициализация подключения к БД и создание таблиц"""
        self.conn = sqlite3.connect(db_name)
        self.cursor = self.conn.cursor()
        self._create_tables()

    def _create_tables(self):
        """Создание таблиц, если они не существуют"""

        # Таблица студентов
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                first_name TEXT NOT NULL,
                last_name TEXT NOT NULL,
                group_name TEXT NOT NULL,
                enrollment_date DATE DEFAULT CURRENT_DATE
            )
        ''')

        # Таблица предметов
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS subjects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE
            )
        ''')

        # Таблица оценок
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS grades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                subject_id INTEGER NOT NULL,
                grade INTEGER NOT NULL CHECK (grade >= 2 AND grade <= 5),
                grade_date DATE DEFAULT CURRENT_DATE,
                FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
                FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE CASCADE
            )
        ''')

        self.conn.commit()

        # Добавление начальных данных, если таблицы пустые
        self._init_default_data()

    def _init_default_data(self):
        """Добавление тестовых данных при первом запуске"""
        self.cursor.execute("SELECT COUNT(*) FROM subjects")
        if self.cursor.fetchone()[0] == 0:
            default_subjects = ["Математика", "Русский язык", "Программирование"]
            for subj in default_subjects:
                self.cursor.execute("INSERT INTO subjects (name) VALUES (?)", (subj,))
            self.conn.commit()

    # === CRUD операции для студентов ===

    def add_student(self, first_name, last_name, group_name):
        """Добавление нового студента"""
        try:
            self.cursor.execute('''
                INSERT INTO students (first_name, last_name, group_name)
                VALUES (?, ?, ?)
            ''', (first_name, last_name, group_name))
            self.conn.commit()
            return self.cursor.lastrowid
        except sqlite3.Error as e:
            print(f"Ошибка при добавлении студента: {e}")
            return None

    def get_all_students(self):
        """Получение списка всех студентов"""
        self.cursor.execute('''
            SELECT id, first_name, last_name, group_name, enrollment_date
            FROM students ORDER BY last_name, first_name
        ''')
        return self.cursor.fetchall()

    def get_student_by_id(self, student_id):
        """Получение информации о студенте по ID"""
        self.cursor.execute('''
            SELECT id, first_name, last_name, group_name, enrollment_date
            FROM students WHERE id = ?
        ''', (student_id,))
        return self.cursor.fetchone()

    def update_student(self, student_id, first_name, last_name, group_name):
        """Обновление данных студента"""
        try:
            self.cursor.execute('''
                UPDATE students
                SET first_name = ?, last_name = ?, group_name = ?
                WHERE id = ?
            ''', (first_name, last_name, group_name, student_id))
            self.conn.commit()
            return True
        except sqlite3.Error as e:
            print(f"Ошибка при обновлении студента: {e}")
            return False

    def delete_student(self, student_id):
        """Удаление студента (оценки удаляются автоматически благодаря CASCADE)"""
        try:
            self.cursor.execute("DELETE FROM students WHERE id = ?", (student_id,))
            self.conn.commit()
            return True
        except sqlite3.Error as e:
            print(f"Ошибка при удалении студента: {e}")
            return False

    # === Работа с предметами ===

    def get_all_subjects(self):
        """Получение списка всех предметов"""
        self.cursor.execute("SELECT id, name FROM subjects ORDER BY name")
        return self.cursor.fetchall()

    def add_subject(self, name):
        """Добавление нового предмета"""
        try:
            self.cursor.execute("INSERT INTO subjects (name) VALUES (?)", (name,))
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            print(f"Предмет '{name}' уже существует")
            return False

    # === Работа с оценками ===

    def add_grade(self, student_id, subject_id, grade):
        """Добавление оценки студенту"""
        if grade < 2 or grade > 5:
            print("Оценка должна быть от 2 до 5")
            return False
        try:
            self.cursor.execute('''
                INSERT INTO grades (student_id, subject_id, grade)
                VALUES (?, ?, ?)
            ''', (student_id, subject_id, grade))
            self.conn.commit()
            return True
        except sqlite3.Error as e:
            print(f"Ошибка при добавлении оценки: {e}")
            return False

    def get_student_grades(self, student_id):
        """Получение всех оценок студента с названиями предметов"""
        self.cursor.execute('''
            SELECT s.name, g.grade, g.grade_date
            FROM grades g
            JOIN subjects s ON g.subject_id = s.id
            WHERE g.student_id = ?
            ORDER BY g.grade_date DESC
        ''', (student_id,))
        return self.cursor.fetchall()

    def get_student_average_grade(self, student_id):
        """Расчёт среднего балла студента"""
        self.cursor.execute('''
            SELECT AVG(grade) FROM grades WHERE student_id = ?
        ''', (student_id,))
        result = self.cursor.fetchone()[0]
        return round(result, 2) if result else 0.0

    def get_group_average_report(self):
        """Получение отчёта по группам: средний балл по каждой группе"""
        self.cursor.execute('''
            SELECT s.group_name, AVG(g.grade) as avg_grade, COUNT(DISTINCT s.id) as student_count
            FROM students s
            LEFT JOIN grades g ON s.id = g.student_id
            GROUP BY s.group_name
            ORDER BY avg_grade DESC
        ''')
        return self.cursor.fetchall()

    def close(self):
        """Закрытие соединения с БД"""
        self.conn.close()


def print_menu():
    """Вывод главного меню"""
    print("\n" + "=" * 50)
    print("СИСТЕМА УЧЁТА ОБУЧАЮЩИХСЯ")
    print("=" * 50)
    print("1. Список студентов")
    print("2. Добавить студента")
    print("3. Редактировать студента")
    print("4. Удалить студента")
    print("5. Добавить оценку")
    print("6. Просмотреть успеваемость студента")
    print("7. Отчёт по группам")
    print("8. Управление предметами")
    print("0. Выход")
    print("-" * 50)


def manage_subjects(db):
    """Подменю управления предметами"""
    while True:
        print("\n--- Управление предметами ---")
        subjects = db.get_all_subjects()
        if subjects:
            print("Существующие предметы:")
            for sid, name in subjects:
                print(f"  {sid}. {name}")
        else:
            print("Список предметов пуст")

        print("\n1. Добавить предмет")
        print("2. Вернуться в главное меню")

        choice = input("Выберите действие: ").strip()
        if choice == "1":
            name = input("Введите название предмета: ").strip()
            if name:
                db.add_subject(name)
            else:
                print("Название не может быть пустым")
        elif choice == "2":
            break
        else:
            print("Неверный выбор")


def main():
    """Основная функция программы"""
    db = StudentDatabase()

    while True:
        print_menu()
        choice = input("Выберите действие: ").strip()

        if choice == "1":  # Список студентов
            students = db.get_all_students()
            if students:
                print("\n--- СПИСОК СТУДЕНТОВ ---")
                print(f"{'ID':<4} {'Фамилия':<15} {'Имя':<12} {'Группа':<10} {'Дата поступления':<12}")
                print("-" * 60)
                for s in students:
                    print(f"{s[0]:<4} {s[2]:<15} {s[1]:<12} {s[3]:<10} {s[4]}")
            else:
                print("\nСписок студентов пуст")

        elif choice == "2":  # Добавить студента
            print("\n--- ДОБАВЛЕНИЕ СТУДЕНТА ---")
            first_name = input("Имя: ").strip()
            last_name = input("Фамилия: ").strip()
            group_name = input("Группа: ").strip()
            if first_name and last_name and group_name:
                student_id = db.add_student(first_name, last_name, group_name)
                print(f"Студент добавлен с ID: {student_id}")
            else:
                print("Все поля обязательны для заполнения")

        elif choice == "3":  # Редактировать студента
            students = db.get_all_students()
            if not students:
                print("Нет студентов для редактирования")
                continue

            print("\n--- РЕДАКТИРОВАНИЕ СТУДЕНТА ---")
            for s in students:
                print(f"{s[0]}. {s[2]} {s[1]} ({s[3]})")

            try:
                student_id = int(input("Введите ID студента: "))
                student = db.get_student_by_id(student_id)
                if student:
                    print(f"Текущие данные: {student[2]} {student[1]}, группа {student[3]}")
                    first_name = input(f"Новое имя ({student[1]}): ").strip() or student[1]
                    last_name = input(f"Новая фамилия ({student[2]}): ").strip() or student[2]
                    group_name = input(f"Новая группа ({student[3]}): ").strip() or student[3]
                    db.update_student(student_id, first_name, last_name, group_name)
                    print("Данные обновлены")
                else:
                    print("Студент не найден")
            except ValueError:
                print("Неверный формат ID")

        elif choice == "4":  # Удалить студента
            students = db.get_all_students()
            if not students:
                print("Нет студентов для удаления")
                continue

            print("\n--- УДАЛЕНИЕ СТУДЕНТА ---")
            for s in students:
                print(f"{s[0]}. {s[2]} {s[1]} ({s[3]})")

            try:
                student_id = int(input("Введите ID студента для удаления: "))
                confirm = input(f"Вы уверены? (да/нет): ").strip().lower()
                if confirm in ['да', 'yes', 'y']:
                    if db.delete_student(student_id):
                        print("Студент удалён")
                    else:
                        print("Ошибка при удалении")
                else:
                    print("Удаление отменено")
            except ValueError:
                print("Неверный формат ID")

        elif choice == "5":  # Добавить оценку
            students = db.get_all_students()
            if not students:
                print("Нет студентов для добавления оценок")
                continue

            print("\n--- ДОБАВЛЕНИЕ ОЦЕНКИ ---")
            for s in students:
                print(f"{s[0]}. {s[2]} {s[1]} ({s[3]})")

            try:
                student_id = int(input("Введите ID студента: "))
                student = db.get_student_by_id(student_id)
                if not student:
                    print("Студент не найден")
                    continue

                subjects = db.get_all_subjects()
                if not subjects:
                    print("Нет предметов. Сначала добавьте предметы")
                    continue

                print("Предметы:")
                for sid, name in subjects:
                    print(f"  {sid}. {name}")

                subject_id = int(input("Введите ID предмета: "))
                grade = int(input("Введите оценку (2-5): "))

                db.add_grade(student_id, subject_id, grade)
                print("Оценка добавлена")
            except ValueError:
                print("Неверный формат ввода")

        elif choice == "6":  # Просмотреть успеваемость
            students = db.get_all_students()
            if not students:
                print("Нет студентов")
                continue

            print("\n--- УСПЕВАЕМОСТЬ СТУДЕНТА ---")
            for s in students:
                print(f"{s[0]}. {s[2]} {s[1]} ({s[3]})")

            try:
                student_id = int(input("Введите ID студента: "))
                student = db.get_student_by_id(student_id)
                if student:
                    print(f"\nСтудент: {student[2]} {student[1]}, группа {student[3]}")
                    avg = db.get_student_average_grade(student_id)
                    print(f"Средний балл: {avg}")

                    grades = db.get_student_grades(student_id)
                    if grades:
                        print("\nОценки:")
                        for subj, grade, date_ in grades:
                            print(f"  {subj}: {grade} ({date_})")
                    else:
                        print("Оценок пока нет")
                else:
                    print("Студент не найден")
            except ValueError:
                print("Неверный формат ID")

        elif choice == "7":  # Отчёт по группам
            print("\n--- ОТЧЁТ ПО ГРУППАМ ---")
            report = db.get_group_average_report()
            if report:
                print(f"{'Группа':<15} {'Средний балл':<15} {'Кол-во студентов':<15}")
                print("-" * 45)
                for group, avg, count in report:
                    avg_str = f"{avg:.2f}" if avg else "нет оценок"
                    print(f"{group:<15} {avg_str:<15} {count:<15}")
            else:
                print("Нет данных для отчёта")

        elif choice == "8":  # Управление предметами
            manage_subjects(db)

        elif choice == "0":  # Выход
            print("До свидания!")
            db.close()
            break

        else:
            print("Неверный выбор. Попробуйте снова.")


if __name__ == "__main__":
    main()