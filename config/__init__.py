# Truco clave para conectar Django con MySQL en Windows sin errores de compilación:
# Usamos PyMySQL (100% Python) y le decimos a Django que lo trate como MySQLdb.
import pymysql

pymysql.install_as_MySQLdb()
