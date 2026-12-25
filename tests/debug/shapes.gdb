set confirm off
set width 0
set style enabled off
set print pretty on
break main
break shapes.h:2
break give
break hiding
break jumping
run
ptype loop
whatis loop
ptype struct List
ptype Mix
ptype Level
print mix
print mix.level
ptype struct Deep
print deep
print /x bits
print bits
ptype struct Bits
ptype /o struct Bits
ptype /o struct Tight
ptype /o union Num
ptype /o struct Deep
ptype struct Tail
print tight
print num.d
ptype union Num
print rows
whatis rows
whatis rows[0]
whatis moving
whatis shared
print shared
whatis lone
whatis fixed_row
print fixed_row
whatis handler
ptype handler
print big
whatis four
print four
print four[1]
print turn
print sc
print elsewhere
whatis loop.who
ptype loop.who
whatis give
ptype hiding
info line jumping
continue
info args
print d.inner[2]
finish
continue
next
next
next
next
print r
print r2
print still
print x
next
next
info locals
finish
continue
next
next
next
next
next
next
info locals
finish
continue
info source
info args
next
info locals
bt
finish
next
next
next
next
next
next
info locals
continue
