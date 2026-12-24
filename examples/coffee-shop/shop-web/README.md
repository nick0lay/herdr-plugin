# shop-web

Web pages of the coffee shop. Plain HTML, CSS and JavaScript, nothing to build. Start shop-api,
then open the files in a browser.

- `index.html`: the shop page, with the menu and ordering
- `admin.html`: the admin panel, with orders, stock per drink and opening a new day
- `shop.js` and `style.css`: shared by both pages. The address of the API is in `shop.js`.

Log in to the admin panel with user name `admin` and password `admin`. **The login is a mock**:
the credentials are public, and `POST /open`, `GET /stock` and `GET /orders` of the API work
without it.
