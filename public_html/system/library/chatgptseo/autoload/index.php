<?php

$file = '5.6.php';
if (version_compare(PHP_VERSION, '8.1.0') >= 0) {
    $file = '8.1.php';
} elseif (version_compare(PHP_VERSION, '7.4.0') >= 0) {
    $file = '7.4.php';
} elseif (version_compare(PHP_VERSION, '7.2.0') >= 0) {
    $file = '7.2.php';
} elseif (version_compare(PHP_VERSION, '7.1.0') >= 0) {
    $file = '7.1.php';
} else {
	$file = '5.6.php';
}

require_once( DIR_SYSTEM . 'library/chatgptseo/autoload/' . $file);


?>