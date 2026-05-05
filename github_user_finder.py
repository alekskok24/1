import tkinter as tk
from tkinter import ttk, messagebox
import json
import os
from datetime import datetime
from threading import Thread

class GitHubUserFinder:
    def __init__(self, root):
        self.root = root
        self.root.title("GitHub User Finder")
        self.root.geometry("800x600")
        self.root.minsize(700, 500)

        # Файл для хранения избранных
        self.favorites_file = "favorites.json"
        self.favorites = self.load_favorites()

        # Переменные
        self.search_var = tk.StringVar()
        self.users_list = []
        self.current_results = []

        # Интерфейс
        self.create_widgets()
        self.update_favorites_list()

    def create_widgets(self):
        # Верхняя панель поиска
        search_frame = tk.Frame(self.root)
        search_frame.pack(pady=10, padx=10, fill=tk.X)

        tk.Label(search_frame, text="Поиск пользователя GitHub:", font=("Arial", 12)).pack(side=tk.LEFT, padx=5)

        self.search_entry = tk.Entry(search_frame, textvariable=self.search_var, font=("Arial", 12), width=30)
        self.search_entry.pack(side=tk.LEFT, padx=5)
        self.search_entry.bind("<Return>", lambda event: self.search_users())

        self.search_btn = tk.Button(search_frame, text="🔍 Найти", command=self.search_users, 
                                     bg="#4CAF50", fg="white", font=("Arial", 10), padx=15)
        self.search_btn.pack(side=tk.LEFT, padx=5)

        self.clear_btn = tk.Button(search_frame, text="Очистить", command=self.clear_search,
                                    bg="#f44336", fg="white", font=("Arial", 10), padx=15)
        self.clear_btn.pack(side=tk.LEFT, padx=5)

        # Основной контент (два фрейма)
        main_frame = tk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        # Левая панель - результаты поиска
        left_frame = tk.Frame(main_frame)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))

        tk.Label(left_frame, text="Результаты поиска:", font=("Arial", 12, "bold")).pack(anchor=tk.W, pady=5)

        # Список результатов с прокруткой
        results_scroll = tk.Scrollbar(left_frame)
        results_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.results_listbox = tk.Listbox(left_frame, yscrollcommand=results_scroll.set, 
                                           font=("Arial", 10), height=20)
        self.results_listbox.pack(fill=tk.BOTH, expand=True)
        results_scroll.config(command=self.results_listbox.yview)

        # Кнопки для результатов
        results_btn_frame = tk.Frame(left_frame)
        results_btn_frame.pack(pady=5)

        self.add_fav_btn = tk.Button(results_btn_frame, text="⭐ Добавить в избранное", 
                                      command=self.add_to_favorites, bg="#FFC107", font=("Arial", 10))
        self.add_fav_btn.pack(side=tk.LEFT, padx=5)

        self.view_profile_btn = tk.Button(results_btn_frame, text="👤 Просмотр профиля", 
                                           command=self.view_profile, bg="#2196F3", fg="white", font=("Arial", 10))
        self.view_profile_btn.pack(side=tk.LEFT, padx=5)

        # Правая панель - избранное
        right_frame = tk.Frame(main_frame)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 0))

        tk.Label(right_frame, text="⭐ Избранные пользователи:", font=("Arial", 12, "bold")).pack(anchor=tk.W, pady=5)

        # Список избранных
        fav_scroll = tk.Scrollbar(right_frame)
        fav_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.favorites_listbox = tk.Listbox(right_frame, yscrollcommand=fav_scroll.set,
                                             font=("Arial", 10), height=20, bg="#FFF9C4")
        self.favorites_listbox.pack(fill=tk.BOTH, expand=True)
        fav_scroll.config(command=self.favorites_listbox.yview)

        # Кнопки для избранного
        fav_btn_frame = tk.Frame(right_frame)
        fav_btn_frame.pack(pady=5)

        self.remove_fav_btn = tk.Button(fav_btn_frame, text="❌ Удалить из избранного", 
                                         command=self.remove_from_favorites, bg="#f44336", fg="white", font=("Arial", 10))
        self.remove_fav_btn.pack(side=tk.LEFT, padx=5)

        # Статус бар
        self.status_bar = tk.Label(self.root, text="Готов к работе", relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)

    def load_favorites(self):
        """Загрузка избранных из JSON файла"""
        if os.path.exists(self.favorites_file):
            try:
                with open(self.favorites_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                return []
        return []

    def save_favorites(self):
        """Сохранение избранных в JSON файл"""
        with open(self.favorites_file, 'w', encoding='utf-8') as f:
            json.dump(self.favorites, f, indent=2, ensure_ascii=False)

    def update_favorites_list(self):
        """Обновление отображения списка избранных"""
        self.favorites_listbox.delete(0, tk.END)
        for user in self.favorites:
            display_text = f"@{user['login']} - {user.get('name', 'No name')}"
            self.favorites_listbox.insert(tk.END, display_text)

    def validate_input(self):
        """Проверка корректности ввода"""
        search_query = self.search_var.get().strip()
        if not search_query:
            messagebox.showwarning("Предупреждение", "Поле поиска не может быть пустым!")
            return False
        return True

    def search_users(self):
        """Поиск пользователей через GitHub API"""
        if not self.validate_input():
            return

        # Отключаем кнопки на время поиска
        self.search_btn.config(state=tk.DISABLED, text="⏳ Поиск...")
        self.status_bar.config(text="Поиск пользователей...")

        # Запускаем поиск в отдельном потоке
        Thread(target=self._search_thread, daemon=True).start()

    def _search_thread(self):
        """Поток для выполнения API запроса"""
        query = self.search_var.get().strip()

        try:
            # GitHub API для поиска пользователей
            url = f"https://api.github.com/search/users?q={query}&per_page=30"
            headers = {
                'Accept': 'application/vnd.github.v3+json',
                'User-Agent': 'GitHub-User-Finder-App'
            }

            response = requests.get(url, headers=headers, timeout=10)

            if response.status_code == 200:
                data = response.json()
                self.current_results = data.get('items', [])

                # Обновляем UI в главном потоке
                self.root.after(0, self.update_results_list)
                self.root.after(0, lambda: self.status_bar.config(
                    text=f"Найдено пользователей: {len(self.current_results)}"))
            else:
                self.root.after(0, lambda: messagebox.showerror(
                    "Ошибка API", f"Ошибка {response.status_code}: {response.json().get('message', 'Неизвестная ошибка')}"))
                self.root.after(0, lambda: self.status_bar.config(text="Ошибка поиска"))

        except requests.exceptions.RequestException as e:
            self.root.after(0, lambda: messagebox.showerror("Ошибка сети", f"Не удалось подключиться к GitHub API\n{str(e)}"))
            self.root.after(0, lambda: self.status_bar.config(text="Ошибка сети"))
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Ошибка", f"Произошла ошибка: {str(e)}"))
            self.root.after(0, lambda: self.status_bar.config(text="Ошибка"))

        finally:
            self.root.after(0, lambda: self.search_btn.config(state=tk.NORMAL, text="🔍 Найти"))

    def update_results_list(self):
        """Обновление списка результатов поиска"""
        self.results_listbox.delete(0, tk.END)
        for user in self.current_results:
            display_text = f"@{user['login']} - ID: {user['id']}"
            self.results_listbox.insert(tk.END, display_text)

    def get_selected_user_from_results(self):
        """Получение выбранного пользователя из результатов поиска"""
        selection = self.results_listbox.curselection()
        if not selection:
            messagebox.showwarning("Предупреждение", "Сначала выберите пользователя из результатов поиска!")
            return None

        index = selection[0]
        if index < len(self.current_results):
            return self.current_results[index]
        return None

    def get_user_details(self, username):
        """Получение детальной информации о пользователе"""
        try:
            url = f"https://api.github.com/users/{username}"
            headers = {
                'Accept': 'application/vnd.github.v3+json',
                'User-Agent': 'GitHub-User-Finder-App'
            }
            response = requests.get(url, headers=headers, timeout=10)

            if response.status_code == 200:
                return response.json()
            return None
        except:
            return None

    def add_to_favorites(self):
        """Добавление пользователя в избранное"""
        user = self.get_selected_user_from_results()
        if not user:
            return

        # Проверяем, не добавлен ли уже пользователь
        for fav in self.favorites:
            if fav['login'] == user['login']:
                messagebox.showinfo("Информация", f"Пользователь @{user['login']} уже в избранном!")
                return

        # Получаем детальную информацию
        self.status_bar.config(text=f"Загрузка информации о @{user['login']}...")
        details = self.get_user_details(user['login'])

        favorite_user = {
            'login': user['login'],
            'id': user['id'],
            'avatar_url': user.get('avatar_url', ''),
            'html_url': user.get('html_url', ''),
            'name': details.get('name', 'Не указано'),
            'company': details.get('company', 'Не указано'),
            'blog': details.get('blog', 'Не указано'),
            'location': details.get('location', 'Не указано'),
            'bio': details.get('bio', 'Нет описания'),
            'public_repos': details.get('public_repos', 0),
            'followers': details.get('followers', 0),
            'following': details.get('following', 0),
            'created_at': details.get('created_at', ''),
            'added_to_favorites': datetime.now().isoformat()
        }

        self.favorites.append(favorite_user)
        self.save_favorites()
        self.update_favorites_list()

        self.status_bar.config(text=f"@{user['login']} добавлен в избранное")
        messagebox.showinfo("Успех", f"Пользователь @{user['login']} добавлен в избранное!")

    def remove_from_favorites(self):
        """Удаление пользователя из избранного"""
        selection = self.favorites_listbox.curselection()
        if not selection:
            messagebox.showwarning("Предупреждение", "Выберите пользователя из списка избранных!")
            return

        index = selection[0]
        removed_user = self.favorites.pop(index)
        self.save_favorites()
        self.update_favorites_list()

        self.status_bar.config(text=f"@{removed_user['login']} удален из избранного")
        messagebox.showinfo("Успех", f"Пользователь @{removed_user['login']} удален из избранного!")

    def view_profile(self):
        """Просмотр детальной информации о пользователе"""
        # Сначала проверяем, выбран ли пользователь в избранных
        fav_selection = self.favorites_listbox.curselection()
        if fav_selection:
            index = fav_selection[0]
            user = self.favorites[index]
            self.show_user_details(user)
            return

        # Если нет, проверяем результаты поиска
        user = self.get_selected_user_from_results()
        if user:
            self.status_bar.config(text=f"Загрузка профиля @{user['login']}...")
            Thread(target=self._load_profile_thread, args=(user['login'],), daemon=True).start()
            return

        messagebox.showwarning("Предупреждение", "Выберите пользователя из результатов поиска или избранного!")

    def _load_profile_thread(self, username):
        """Поток для загрузки профиля"""
        details = self.get_user_details(username)
        self.root.after(0, lambda: self.show_user_details(details) if details else self.show_error_profile(username))

    def show_user_details(self, user):
        """Отображение окна с детальной информацией о пользователе"""
        details_window = tk.Toplevel(self.root)
        details_window.title(f"Профиль: @{user['login']}")
        details_window.geometry("500x600")

        # Основной фрейм с прокруткой
        canvas = tk.Canvas(details_window)
        scrollbar = tk.Scrollbar(details_window, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas)

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        # Добавляем информацию
        info = [
            ("Логин", f"@{user['login']}"),
            ("Имя", user.get('name', 'Не указано')),
            ("Компания", user.get('company', 'Не указано')),
            ("Локация", user.get('location', 'Не указано')),
            ("Репозитории", str(user.get('public_repos', 0))),
            ("Подписчики", str(user.get('followers', 0))),
            ("Подписки", str(user.get('following', 0))),
            ("Сайт/Блог", user.get('blog', 'Не указано')),
            ("О себе", user.get('bio', 'Нет описания')),
            ("Аккаунт создан", user.get('created_at', 'Не указано')[:10] if user.get('created_at') else 'Не указано')
        ]

        for i, (label, value) in enumerate(info):
            tk.Label(scrollable_frame, text=f"{label}:", font=("Arial", 10, "bold"), anchor=tk.W).grid(
                row=i, column=0, sticky=tk.W, padx=10, pady=5)
            tk.Label(scrollable_frame, text=value, font=("Arial", 10), anchor=tk.W, wraplength=350).grid(
                row=i, column=1, sticky=tk.W, padx=10, pady=5)

        # Ссылка на профиль
        if user.get('html_url'):
            tk.Label(scrollable_frame, text="Ссылка:", font=("Arial", 10, "bold"), anchor=tk.W).grid(
                row=len(info), column=0, sticky=tk.W, padx=10, pady=5)
            link_label = tk.Label(scrollable_frame, text=user['html_url'], fg="blue", cursor="hand2", font=("Arial", 9))
            link_label.grid(row=len(info), column=1, sticky=tk.W, padx=10, pady=5)
            link_label.bind("<Button-1>", lambda e: self.open_url(user['html_url']))

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def show_error_profile(self, username):
        """Показать ошибку при загрузке профиля"""
        messagebox.showerror("Ошибка", f"Не удалось загрузить профиль пользователя @{username}")

    def open_url(self, url):
        """Открыть URL в браузере"""
        import webbrowser
        webbrowser.open(url)

    def clear_search(self):
        """Очистка поиска"""
        self.search_var.set("")
        self.results_listbox.delete(0, tk.END)
        self.current_results = []
        self.status_bar.config(text="Поиск очищен")

def main():
    root = tk.Tk()
    app = GitHubUserFinder(root)
    root.mainloop()

if __name__ == "__main__":
    main()
