from flask import Flask, render_template, request, redirect, url_for, flash, send_from_directory, abort
from werkzeug.utils import secure_filename
from koneksi import get_db_connection 
import os
import uuid

UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx', 'jpg', 'jpeg', 'png'}

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.secret_key = 'supersecretkeyforflashmessages' 

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

def allowed_file(filename):
    """Memeriksa ekstensi file yang diizinkan."""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    conn = get_db_connection()
    surat_data = []
    
    search_query = request.args.get('q', '')
    filter_jenis = request.args.get('jenis', '')
    filter_status = request.args.get('status', '')
    filter_tanggal = request.args.get('tanggal', '')

    where_clauses = []
    query_params = []

    if search_query:
        where_clauses.append("(nomor_surat LIKE %s OR perihal LIKE %s OR asal_tujuan LIKE %s)")
        query_params.extend([f"%{search_query}%", f"%{search_query}%", f"%{search_query}%"])
    
    if filter_jenis:
        where_clauses.append("jenis_surat = %s")
        query_params.append(filter_jenis)

    if filter_status:
        where_clauses.append("status = %s")
        query_params.append(filter_status)

    if filter_tanggal:
        where_clauses.append("tanggal_surat = %s")
        query_params.append(filter_tanggal)

    sql = "SELECT * FROM surat"
    if where_clauses:
        sql += " WHERE " + " AND ".join(where_clauses)
    
    sql += " ORDER BY tanggal_surat DESC"
    
    if conn:
        try:
            with conn.cursor() as cursor:
                cursor.execute(sql, tuple(query_params))
                surat_data = cursor.fetchall()
        except Exception as e:
            print(f"Error saat menjalankan query pencarian/filter: {e}")
            flash('Terjadi kesalahan saat memuat data surat.', 'danger')
        finally:
            conn.close()

    return render_template('index.html', surat=surat_data)


@app.route('/tambah', methods=['GET', 'POST'])
def tambah_surat():
    if request.method == 'POST':

        nomor_surat = request.form['nomor_surat']
        jenis_surat = request.form['jenis_surat']
        tanggal_surat = request.form['tanggal_surat']
        perihal = request.form['perihal']
        asal_tujuan = request.form['asal_tujuan']
        status = request.form['status']
        file_path = "" 

        if 'file_surat' in request.files:
            file = request.files['file_surat']
            if file.filename == '':
                flash('File surat wajib diisi.', 'danger')
                return redirect(request.url)
            
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                unique_filename = str(uuid.uuid4()) + "_" + filename
                save_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
                file.save(save_path)
                file_path = unique_filename
            else:
                flash('Format file tidak diizinkan.', 'danger')
                return redirect(request.url)

        conn = get_db_connection()
        if conn:
            try:
                with conn.cursor() as cursor:
                    sql = """INSERT INTO surat 
                             (nomor_surat, jenis_surat, tanggal_surat, perihal, asal_tujuan, status, file_path) 
                             VALUES (%s, %s, %s, %s, %s, %s, %s)"""
                    cursor.execute(sql, (nomor_surat, jenis_surat, tanggal_surat, perihal, asal_tujuan, status, file_path))
                
                conn.commit()
                flash('Surat berhasil ditambahkan!', 'success')
                return redirect(url_for('index'))
            
            except Exception as e:
                print(f"Error saat menyimpan data: {e}")
                flash('Error saat menyimpan data, periksa log konsol.', 'danger')
                if file_path and os.path.exists(os.path.join(app.config['UPLOAD_FOLDER'], file_path)):
                     os.remove(os.path.join(app.config['UPLOAD_FOLDER'], file_path))
                return redirect(request.url)
            finally:
                conn.close()

    return render_template('tambah.html')


@app.route('/hapus/<int:id>', methods=['POST'])
def hapus_surat(id):
    conn = get_db_connection()
    old_file_path = None
    
    if conn:
        try:
            with conn.cursor() as cursor:
                sql_select = "SELECT file_path FROM surat WHERE id = %s"
                cursor.execute(sql_select, (id,))
                result = cursor.fetchone()
                if result:
                    old_file_path = result.get('file_path')

                sql_delete = "DELETE FROM surat WHERE id = %s"
                cursor.execute(sql_delete, (id,))
            
            conn.commit()
            flash(f'Surat dengan ID {id} berhasil dihapus.', 'success')

            if old_file_path:
                file_to_delete = os.path.join(app.config['UPLOAD_FOLDER'], old_file_path)
                if os.path.exists(file_to_delete):
                    os.remove(file_to_delete)
                    print(f"File lama berhasil dihapus: {old_file_path}")
                else:
                    print(f"Peringatan: File lama tidak ditemukan di disk: {old_file_path}")
            
            return redirect(url_for('index'))
            
        except Exception as e:
            print(f"Error saat menghapus data: {e}")
            flash('Error saat menghapus data, periksa log konsol.', 'danger')
            return redirect(url_for('index'))
        finally:
            conn.close()
    
    return redirect(url_for('index'))


@app.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit_surat(id):
    conn = get_db_connection()
    surat = None
    
    if conn:
        try:
            with conn.cursor() as cursor:
                sql_select = "SELECT * FROM surat WHERE id = %s"
                cursor.execute(sql_select, (id,))
                surat = cursor.fetchone()
                
                if not surat:
                    flash('Surat tidak ditemukan.', 'warning')
                    return redirect(url_for('index'))
                
                if request.method == 'POST':
                    nomor_surat = request.form['nomor_surat']
                    jenis_surat = request.form['jenis_surat']
                    tanggal_surat = request.form['tanggal_surat']
                    perihal = request.form['perihal']
                    asal_tujuan = request.form['asal_tujuan']
                    status = request.form['status']
                    
                    old_file_path = surat.get('file_path', '')
                    new_file_path = old_file_path 

                    if 'file_surat' in request.files:
                        file = request.files['file_surat']
                        if file.filename != '': 
                            if file and allowed_file(file.filename):
                                if old_file_path:
                                    file_to_delete = os.path.join(app.config['UPLOAD_FOLDER'], old_file_path)
                                    if os.path.exists(file_to_delete):
                                        os.remove(file_to_delete)
                                
                                filename = secure_filename(file.filename)
                                unique_filename = str(uuid.uuid4()) + "_" + filename
                                save_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
                                file.save(save_path)
                                new_file_path = unique_filename
                            else:
                                flash('Format file baru tidak diizinkan. Perubahan lain telah dibatalkan.', 'danger')
                                return redirect(request.url)

                    sql_update = """UPDATE surat SET 
                                     nomor_surat = %s, jenis_surat = %s, tanggal_surat = %s, 
                                     perihal = %s, asal_tujuan = %s, status = %s, file_path = %s
                                     WHERE id = %s"""
                    cursor.execute(sql_update, (
                        nomor_surat, jenis_surat, tanggal_surat, perihal, 
                        asal_tujuan, status, new_file_path, id
                    ))
                    conn.commit()
                    flash('Perubahan surat berhasil disimpan!', 'success')
                    return redirect(url_for('index'))

                return render_template('edit.html', surat=surat)
        
        except Exception as e:
            print(f"Error saat mengedit data: {e}")
            flash('Error saat mengedit data, periksa log konsol.', 'danger')
            return redirect(url_for('index'))
        finally:
            conn.close()
    
    return redirect(url_for('index'))


@app.route('/download/<int:id>')
def download_file(id):
    conn = get_db_connection()
    file_path = None
    original_filename = None
    
    if conn:
        try:
            with conn.cursor() as cursor:
                sql_select = "SELECT file_path FROM surat WHERE id = %s"
                cursor.execute(sql_select, (id,))
                result = cursor.fetchone()
                
                if result and result.get('file_path'):
                    file_path = result['file_path']
                    parts = file_path.split('_', 1)
                    if len(parts) > 1:
                        original_filename = parts[1]
                    else:
                        original_filename = file_path
                    
        except Exception as e:
            print(f"Error saat mengambil data file: {e}")
            conn.close()
            abort(404)

        finally:
            conn.close()

    if file_path:
        try:
            return send_from_directory(app.config['UPLOAD_FOLDER'], 
                                       file_path, 
                                       as_attachment=True, 
                                       download_name=original_filename)
        except FileNotFoundError:
            flash('File yang diminta tidak ditemukan di server.', 'danger')
            abort(404)
    else:
        flash('Tidak ada file terlampir untuk surat ini.', 'danger')
        abort(404)


if __name__ == '__main__':
    if not os.path.exists(UPLOAD_FOLDER):
        os.makedirs(UPLOAD_FOLDER)
        
    app.run(debug=True)
