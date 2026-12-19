@echo off
echo فتح المنفذ 5455 في جدار حماية ويندوز للسماح بالاتصال من الموبايل...
netsh advfirewall firewall add rule name="StoreAdStudioPRO_5455" dir=in action=allow protocol=TCP localport=5455
echo تم! افتح الآن من هاتفك على نفس شبكة الواي فاي: http://192.168.0.29:5455
pause
