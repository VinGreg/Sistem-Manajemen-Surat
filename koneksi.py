import pymysql.cursors

def get_db_connection():
    """Membuka dan mengembalikan objek koneksi database."""
    try:
        connection = pymysql.connect(
            host='localhost',
            user='root',      
            password='',        
            database='db_surat',   
            cursorclass=pymysql.cursors.DictCursor 
        )
        return connection
    except Exception as e:
        print(f"Koneksi Database Gagal: {e}")
        return None