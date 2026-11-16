#!/bin/sh
# Se ejecuta una sola vez, al crear la base por primera vez.
# La imagen de MariaDB le da todos los privilegios sobre la base al usuario MARIADB_USER;
# aquí se reducen a los que usa la aplicación (principio de mínimo privilegio, estándar E5).
set -e
mariadb -uroot -p"${MARIADB_ROOT_PASSWORD}" <<SQL
REVOKE ALL PRIVILEGES ON \`${MARIADB_DATABASE}\`.* FROM '${MARIADB_USER}'@'%';
GRANT SELECT, INSERT, UPDATE, DELETE ON \`${MARIADB_DATABASE}\`.* TO '${MARIADB_USER}'@'%';
FLUSH PRIVILEGES;
SQL
echo "Usuario ${MARIADB_USER}: privilegios reducidos a SELECT, INSERT, UPDATE y DELETE."
