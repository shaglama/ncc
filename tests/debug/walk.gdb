set confirm off
set width 0
set style enabled off
set print pretty off
break main
break total
break grid
break many
run
info source
next
next
next
next
next
next
next
info locals
ptype p
ptype head
ptype struct Node
ptype f
ptype word
whatis word
print word
print head
print &head.u
ptype enum Colour
print table
print sizeof(struct Node)
print counter
continue
bt
info locals
next
next
next
next
info locals
next
next
info locals
continue
info args
bt
next
next
next
finish
next
info args
next
next
next
next
next
print a[0][0]
ptype a
print sizeof(a)
print i
print j
print calls
delete
finish
info locals
