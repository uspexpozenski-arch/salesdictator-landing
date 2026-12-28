# salesdictator.ru — Личная страница Андрея Семенюка

Статический лендинг. Директор отделов продаж, разработчик AI-систем.

## Стек

- Чистый HTML5 + CSS3 (без фреймворков и сборщиков)
- WebGL Fluid Simulation — [PavelDoGreat](https://github.com/PavelDoGreat/WebGL-Fluid-Simulation) (MIT), адаптирован: синяя палитра, canvas pointer-events:none
- Шрифты: Inter + JetBrains Mono (Google Fonts)

## Файлы

| Файл | Описание |
|------|----------|
| `index.html` | Вся страница |
| `style.css` | Стили: тёмная тема, синие акценты #3b82f6 |
| `fluid.js` | WebGL-эффект на фоне |
| `avatar.mp4`, `avatar.jpg` | Видео-аватар без звука и его первый кадр-обложка |
| `img/` | Картинки в карточках проектов (скриншоты сайтов; `voyager.jpg` — обложка из проекта игры) |
| `og.jpg` | Обложка для превью ссылки в мессенджерах (1200×630) |
| `apple-touch-icon.png` | Иконка для телефонов |
| `robots.txt`, `sitemap.xml` | Для поисковиков; при правках страницы обновлять `lastmod` в карте |
| `d7f73e0c9db32f238d6cc212bb278819.txt` | Ключ IndexNow (не секрет, должен лежать в корне сайта) |

## Структура страницы

- **Hero** — оффер в заголовке (имя — строкой выше), текст, кнопки, статистика; справа аватар + system status terminal
- **// 01 Мои проекты** — сетка в два столбца, у каждой карточки картинка или схема: GetCount, По сути, Who Ate?, VOYAGER OPS, затем без картинок — В курсе, Get-Poster (приватный)
- **// 02 Результаты клиентов** — три отзыва клиентов GetCount с цифрами (тексты взяты с getcount.ru) + кнопка «Написать»
- **// 03 Кейсы канала** — кейсы из Telegram-канала @salesdictator
- **// 04 Услуги** — четыре блока без цен: отдел продаж, CRM и автоматизация, боты и ИИ, приложения и игры + кнопка «Написать»
- **// 05 Процесс** — 4 шага работы
- **// 06 Мои скиллы** — `$ hard-skills.yml`
- **// 07 Контакты** — terminal-блок + карточки (TG, MAX, WA, YouTube, Email) + hacker-кнопка

## Локальный запуск

```bash
python -m http.server 8765
# открыть http://localhost:8765
```

## Деплой

**Сервер:** `185.255.179.64` (Ubuntu 24.04), вход по SSH-ключу  
**Домен:** `salesdictator.ru`  
**Папка сайта:** `/var/www/salesdictator/` (владелец `www-data`, не git-репозиторий)  
**Веб-сервер:** nginx, конфиг `/etc/nginx/sites-enabled/salesdictator-landing`, SSL — Let's Encrypt

На том же сервере работают другие сайты и n8n (`n8n.salesdictator.ru`) — не трогать.

### Обновить файлы на сервере

На сервер кладём только то, что нужно сайту: `index.html`, `style.css`, `fluid.js`, `favicon.svg`, `avatar.mp4`, `avatar.jpg`, `og.jpg`, папка `img/`, `apple-touch-icon.png`, `robots.txt`, `sitemap.xml`, файл-ключ IndexNow.
`README.md` и `.gitignore` туда не копировать — папка открыта наружу.

```bash
scp index.html style.css root@185.255.179.64:/var/www/salesdictator/
ssh root@185.255.179.64 "chown www-data:www-data /var/www/salesdictator/* && chmod 644 /var/www/salesdictator/*"
```

Перезапуск не нужен: nginx отдаёт файлы как есть. Стили и скрипты кэшируются у посетителей на 30 дней. При правке `style.css` или `fluid.js` поднять метку `?v=` в ссылке на стили в `index.html`, иначе у вернувшихся посетителей останется старый кэш.

Копии прежних версий лежат на сервере в `/root/backups/salesdictator/`.

### Сообщить Яндексу об изменениях (IndexNow)

После заметной правки страницы:

```bash
curl -G "https://yandex.com/indexnow" \
  --data-urlencode "url=https://salesdictator.ru/" \
  --data-urlencode "key=d7f73e0c9db32f238d6cc212bb278819"
```

Ответ `202` или `200` — принято. Файл-ключ должен оставаться на сервере.

