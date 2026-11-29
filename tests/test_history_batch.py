import sqlite3
from health import flush_history
db=sqlite3.connect(':memory:')
db.execute('create table samples (id integer primary key, epoch real, boot text, mono real, voltage real, current real, temp real, mah real)')
pending=[(i,'boot',i,3.8,-100,40,i) for i in range(5)]
flush_history(db,pending)
assert not pending
assert db.execute('select count(*) from samples').fetchone()[0]==5
flush_history(db,pending)
assert db.execute('select count(*) from samples').fetchone()[0]==5
print('PASS: batched history transaction')
