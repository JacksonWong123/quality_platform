CREATE DATABASE IF NOT EXISTS shop;
CREATE DATABASE IF NOT EXISTS shop_test;
CREATE DATABASE IF NOT EXISTS shop_eval;
CREATE DATABASE IF NOT EXISTS qp;
CREATE DATABASE IF NOT EXISTS qp_test;
CREATE DATABASE IF NOT EXISTS qp_eval;

GRANT ALL ON shop.* TO 'qp'@'%';
GRANT ALL ON `shop\_eval`.* TO 'qp'@'%';
GRANT ALL ON `shop\_test`.* TO 'qp'@'%';
GRANT ALL ON qp.* TO 'qp'@'%';
GRANT ALL ON `qp\_test`.* TO 'qp'@'%';
GRANT ALL ON `qp\_eval`.* TO 'qp'@'%';
