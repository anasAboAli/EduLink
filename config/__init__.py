# PyMySQL provides a pure-Python MySQL driver, avoiding a platform-specific
# mysqlclient build step on Windows and PythonAnywhere.
import pymysql
pymysql.install_as_MySQLdb()
