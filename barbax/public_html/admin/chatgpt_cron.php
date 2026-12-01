<?php

// (c) 2023 the cron without authorization by d1medrol

require_once __DIR__ . "/config.php";
require_once DIR_SYSTEM.'library/chatgptseo/autoload/index.php';
require_once DIR_SYSTEM . "startup.php";

chatgptdecoder(DIR_SYSTEM.'library/chatgptseo/cron.key');

?>