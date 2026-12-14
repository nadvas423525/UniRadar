# Как запустить и обслуживать UniRadar
Для nadvas423525/UniRadar настройка уже выполнена. Для обычного просмотра достаточно [открыть сайт](https://nadvas423525.github.io/UniRadar/). Основная ветка этого репозитория называется `setup-radar`. В новой копии можно использовать `main`.

## 1. Аккаунт
На [GitHub](https://github.com/) нажмите Sign up, укажите почту, выберите пароль и имя, подтвердите адрес по письму. Если аккаунт есть, нажмите Sign in и пройдите проверку входа. Для изменения настроек нужен доступ владельца.

## 2. Новый репозиторий
Если создаёте копию, нажмите + → New repository. В Owner выберите свой аккаунт. В Repository name введите UniRadar. Выберите Public. На GitHub Free Pages доступен для публичных репозиториев. Исходники и данные будут общедоступны. Не добавляйте пароли или личные файлы. Оставьте README, .gitignore и лицензию выключенными. Нажмите Create repository.

## 3. Загрузка
Скачайте Code → Download ZIP из исходного проекта и распакуйте архив. Выберите один способ.

- **Браузер**. На пустой странице репозитория нажмите uploading an existing file, в существующем используйте Add file → Upload files. Перетащите содержимое распакованной папки. В корне должны быть index.html, package.json, package-lock.json, update.py, requirements.txt, tsconfig.json, папки data, parsers, src, public, tests и документы. Нажмите Commit changes. Проверьте скрытые файлы. Если .github отсутствует, откройте Add file → Create new file, введите `.github/workflows/radar.yml`, скопируйте содержимое [из оригинала](.github/workflows/radar.yml) с отступами и нажмите Commit changes. Аналогично добавьте .gitignore. Не загружайте сам архив, node_modules, .venv и dist.
- **GitHub Desktop**. Установите [приложение](https://desktop.github.com/), войдите через Sign in to GitHub.com. File → Clone repository → GitHub.com → UniRadar → Clone. Нажмите Show in Explorer или Show in Finder и перенесите содержимое архива со скрытыми файлами, кроме .git. Проверьте список Changes, в Summary введите «Первая версия», нажмите Commit to main и Push origin либо Publish branch. Для существующего проекта сначала нажмите Fetch origin и Pull origin.
- **Терминал**. Откройте распакованную папку без .git. Подставьте имя владельца вместо USER. Подтвердите вход в Git через браузер.

```sh
git init -b main
git add .
git commit -m "Первая версия UniRadar"
git remote add origin https://github.com/USER/UniRadar.git
git push -u origin main
```

В собственной копии замените nadvas423525/UniRadar в ссылке Actions в src/main.tsx и документации. Если основной ветке дали другое имя, исправьте список push.branches в radar.yml.

## 4. GitHub Actions
Откройте вкладку Actions репозитория. При появлении предупреждения сначала прочитайте workflow, затем нажмите I understand my workflows, go ahead and enable them. Если запуск запрещён, откройте Settings → Actions → General → Actions permissions. Разрешите используемые официальные действия GitHub и нажмите Save. Workflow запрашивает contents: write для JSON, pages: write и id-token: write для публикации. Не выдавайте персональный токен. Проверьте ограничения организации и правила защиты ветки при отказе записи.

В Actions выберите UniRadar слева → Run workflow справа → основная ветка → Run workflow. Обновите список. Откройте строку запуска, затем publish. После успешного шага git config user.name откройте Code → data → radar.json → History. Должен появиться коммит «Обновление расписания», если данные изменились.

## 5. Pages
В Settings → Pages → Build and deployment откройте Source и выберите GitHub Actions. Если первый запуск уже завершился ошибкой, повторите шаг 4. Дождитесь зелёной отметки у deploy-pages. В Settings → Pages нажмите Visit site либо откройте ссылку github-pages на странице запуска. Обычно адрес имеет вид https://USER.github.io/UniRadar/. Первая публикация может занять несколько минут. Проверьте главную и обновите страницу календаря с адресом, заканчивающимся на /#2.

## 6. Проверка расписания
Откройте [Actions → UniRadar hourly](https://github.com/nadvas423525/UniRadar/actions/workflows/hourly.yml). В фильтре Event выберите schedule. Расписание `38 * * * *` задаёт 38-ю минуту каждого часа UTC. При нагрузке возможны задержки и пропуски. Запуски по расписанию читают workflow из основной ветки. Зелёная галочка означает успешное завершение задания. Каждую страницу вуза проверяйте отдельно.

В [Состоянии системы](https://nadvas423525.github.io/UniRadar/#6) сверяйте время последнего успеха, расчётный следующий запуск и результаты отдельных вузов. В Code → data → radar.json сравните run, success, reports и history. При красном значке откройте запуск → publish → первый красный шаг, прочитайте последние строки. После исправления выберите Re-run jobs → Re-run all jobs либо запустите новую версию вручную.

## 7. Пользование
Вставьте URL в браузер компьютера или телефона. На телефоне нажмите меню слева сверху. Для ярлыка используйте «Поделиться → На экран Домой» в Safari или «Добавить на главный экран» в Chrome. Для работы нужен интернет. В разделе «Все мероприятия» задайте вуз и даты. Для архива выберите «Завершено». «Сбросить» очищает фильтры. Сердце сохраняет вуз, закладка — событие. Нажмите название для подробностей и экспорта ICS. «Скачать ICS» выгружает весь отфильтрованный список. Настройки → Экспорт позволяет перенести предпочтения и избранное на другой телефон через Импорт.

## 8. Обслуживание
- Следуйте [инструкции разработчика](CONTRIBUTING.md) для подключения или временного отключения источника. Проверяйте сезонные URL перед началом учебного года.
- Для изменения времени откройте Code → .github/workflows/hourly.yml → карандаш. Например, `27 * * * *` сохраняет интервал в час и меняет минуту. Нажмите Commit changes. Сайт также пересобирается после отправки исходного кода. Перед локальными изменениями выполните git pull --ff-only, так как робот сохраняет JSON.
- Если расписание отключено, выберите Actions → UniRadar → Enable workflow и выполните ручную проверку. После 60 дней без активности в публичном репозитории расписание может отключиться.
- Для восстановления остановите расписание через Actions → UniRadar → … → Disable workflow. Откройте data/radar.json → History → предыдущий исправный коммит → Browse files → data/radar.json → Raw. Сохраните файл, замените текущий в своей копии, проверьте python -m json.tool data/radar.json и сохраните новым коммитом. Исправьте причину повреждения до Enable workflow и Run workflow. Не стирайте историю ветки.
- Стандартные размещённые GitHub runners для публичных репозиториев доступны бесплатно. Избегайте платных larger runners. Для Pages действуют размер сайта до 1 ГБ и мягкий предел передачи 100 ГБ в месяц. Мягкое ограничение 10 сборок в час не применяется к публикации через собственный Actions workflow. Проверяйте Settings → Billing and licensing и размер репозитория.

## 9. Устранение ошибок
| Симптом | Что проверить |
|---|---|
| 404 | Проверьте регистр UniRadar, путь с завершающим /, Source и последний deploy-pages. Убедитесь, что dist/index.html лежит в корне артефакта. |
| Белый экран | Откройте F12 → Network, обновите страницу. Проверьте ответы для assets и data/*.json. Верните --base ./ в npm run build. Убедитесь, что ссылка использует #. |
| 403 в Actions | Проверьте permissions в YAML, Settings → Actions → General, доступ к github-pages и правила ветки. Для Pages выбирайте GitHub Actions. |
| JSON не записывается | Проверьте git push в журнале. При конфликте повторите запуск на последней версии. При JSONDecodeError восстановите снимок по шагу 8. |
| Установка зависимостей | Используйте Python 3.12 и Node 24, активируйте venv, повторите python -m pip install -r requirements.txt и npm ci. После изменения пакетов обновите lock через npm install и сохраните оба файла. |
| Playwright | Сборщикам браузер не нужен. Если добавили браузерный тест, установите python -m pip install playwright и python -m playwright install chromium. Для Linux CI используйте python -m playwright install --with-deps chromium при наличии прав. |
| Нет событий | Сбросьте фильтры, проверьте архив и страницу вуза. При пустом или резко сократившемся списке проверьте разметку и год. |
| Нет автоматических запусков | Проверьте основную ветку, cron, Enable workflow и историю schedule. Попробуйте ручной запуск. |
| Лимиты | Проверьте Billing and licensing, размер артефактов и число запусков. Отключите лишние задания и уменьшите размер публикации. |
| Сайт изменился | Сравните официальную страницу, robots.txt и селектор в parsers. Добавьте тест, исправьте адаптер. При 403 или CAPTCHA оставьте источник отключённым до появления разрешённого канала. |

Официальные справки GitHub по [источнику Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site), [ограничениям](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits), [расписанию](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule) и [ручному запуску](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow).

Если выкладка Pages задержалась, приложение на nadvas423525.github.io/UniRadar/ выбирает более свежий снимок между Pages и открытой веткой setup-radar на raw.githubusercontent.com. При смене ветки обновите адрес в src/main.tsx. Для расписания нужны оба файла из .github/workflows. В Actions выберите UniRadar hourly для проверки таймера.
