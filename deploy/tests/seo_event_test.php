<?php
/**
 * Unit test for deploy/upload/catalog/controller/extension/barbax/seo.php with minimal ocStore stubs.
 * Run: php deploy/tests/seo_event_test.php   (exit code 0 = all checks passed)
 */
error_reporting(E_ALL);

class Controller {
	protected $registry;
	public function __construct($registry) { $this->registry = $registry; }
	public function __get($key) { return $this->registry[$key]; }
}
class StubConfig {
	public $v = array('config_ssl' => 'https://barbax.ru/', 'config_url' => 'http://barbax.ru/', 'config_name' => 'Barbax',
	                  'config_telephone' => '+7 (495) 532-30-66', 'config_email' => 'info@barbax.ru',
	                  'config_logo' => 'catalog/logo.png');
	public function get($k) { return isset($this->v[$k]) ? $this->v[$k] : null; }
}
class StubUrl {
	public function link($route, $args = '') {
		$map = array('common/home' => '', 'product/category' => 'rozetki_i_vyklyuchateli/', 'information/contact' => 'contacts',
		             'information/information' => 'o_kompanii', 'product/special' => 'specials/');
		$page = preg_match('/page=(\d+)/', $args, $m) ? '?page=' . $m[1] : '';
		return 'https://barbax.ru/' . rtrim($map[$route], '/') . ($page ? '/' . $page : '');
	}
}
class StubLog { public function write($m) {} }
class StubRequest { public $get = array(); }
class StubLoader { public function model($m) {} }
class StubCatalog {
	public $rows = array();
	public function getProduct($id) { return isset($this->rows[$id]) ? $this->rows[$id] : array(); }
	public function getCategory($id) { return isset($this->rows[$id]) ? $this->rows[$id] : array('name' => 'Розетки', 'meta_title' => 'set', 'meta_description' => 'set'); }
}
class StubTax { public function calculate($v, $cls, $calc = true) { return $cls == 9 ? $v * 1.2 : $v; } }
class StubCustomer { public $logged = false; public function isLogged() { return $this->logged; } }
class StubResponse { public $out = ''; public function getOutput() { return $this->out; } public function setOutput($o) { $this->out = $o; } }

require __DIR__ . '/../upload/catalog/controller/extension/barbax/seo.php';

$fail = 0;
function check($cond, $name) { global $fail; echo ($cond ? 'ok   ' : 'FAIL ') . $name . "\n"; if (!$cond) $fail++; }
function lds($html) {
	preg_match_all('#<script type="application/ld\+json">(.*?)</script>#s', $html, $m);
	return array_map(function ($j) { return json_decode($j, true); }, $m[1]);
}

$req = new StubRequest();
$products = new StubCatalog();
$categories = new StubCatalog();
$reg = array('config' => new StubConfig(), 'url' => new StubUrl(), 'log' => new StubLog(), 'request' => $req, 'response' => new StubResponse(),
             'load' => new StubLoader(), 'tax' => new StubTax(), 'customer' => new StubCustomer(), 'model_catalog_product' => $products, 'model_catalog_category' => $categories);
$c = new ControllerExtensionBarbaxSeo($reg);
$route = 'x';

// canonical on page 1 of a category, the theme's wrong canonical is replaced, prev/next stay
$req->get = array('route' => 'product/category', 'path' => '24_59');
$data = array('title' => 'Розетки', 'description' => 'desc',
              'links' => array(array('href' => 'https://barbax.ru/?wrong', 'rel' => 'canonical'), array('href' => 'n', 'rel' => 'next')));
check($c->header($route, $data) === null, 'handler returns null');
check($data['links'][0] == array('href' => 'https://barbax.ru/rozetki_i_vyklyuchateli', 'rel' => 'canonical'), 'self canonical page 1');
check(count($data['links']) === 2 && $data['links'][1]['rel'] === 'next', 'one canonical, next kept');
check($data['title'] === 'Розетки', 'title unchanged on page 1');

// page 2: self canonical with page, title/description suffix, SEO text hidden
$req->get = array('route' => 'product/category', 'path' => '24_59', 'page' => '2');
$data = array('title' => 'Розетки', 'description' => 'desc', 'links' => array());
$c->header($route, $data);
check($data['links'][0]['href'] === 'https://barbax.ru/rozetki_i_vyklyuchateli/?page=2', 'self canonical page 2');
check($data['title'] === 'Розетки — страница 2' && strpos($data['description'], 'Страница 2. ') === 0, 'page 2 title/description');
$cat = array('description' => '<p>text</p>');
$c->categoryBefore($route, $cat);
check($cat['description'] === '', 'SEO text only on page 1');

// one H1 per page: module headings in the layout positions are demoted, the page heading is not touched
$req->get = array('route' => 'product/category', 'path' => '24');
$cat = array('heading_title' => 'Рамки Werkel', 'description' => '<h1>не трогать</h1>',
             'column_left' => '<div class="html"><h1 style="color:red">Розетки</h1><H1 class="title big">Выключатели</h1 ></div>',
             'content_bottom' => "<h1>Тёплый\n<b>пол</b></h1><h10>x</h10><h1x>", 'content_top' => '<h2>ok</h2>', 'column_right' => array());
$c->categoryBefore($route, $cat);
$css = '<style>' . ControllerExtensionBarbaxSeo::H1_CSS . '</style>';
check($cat['column_left'] === $css . '<div class="html"><div class="barbax-h1" style="color:red">Розетки</div><div class="barbax-h1 title big">Выключатели</div></div>', 'demote column_left, style once: ' . $cat['column_left']);
check($cat['content_bottom'] === "<div class=\"barbax-h1\">Тёплый\n<b>пол</b></div><h10>x</h10><h1x>", 'demote multi-line, other tags kept: ' . $cat['content_bottom']);
check(ControllerExtensionBarbaxSeo::H1_CSS === file_get_contents(__DIR__ . '/../../experiments/live/barbax_h1.css'), 'H1_CSS = experiments/live/barbax_h1.css (checked on the live pages)');
check($cat['description'] === '<h1>не трогать</h1>' && $cat['content_top'] === '<h2>ok</h2>' && $cat['column_right'] === array(), 'description and other positions untouched');
$n = 0;
check(ControllerExtensionBarbaxSeo::demoteH1("<h1 class='a'>x</h1><h1>y</h1>", $n) === "<div class='barbax-h1 a'>x</div><div class=\"barbax-h1\">y</div>" && $n === 2, 'demoteH1 count and single quotes');
$prod = array('content_bottom' => '<h1>x</h1>');
check($c->modulesBefore($route, $prod) === null && $prod['content_bottom'] === $css . '<div class="barbax-h1">x</div>', 'modulesBefore on product/information');

// search: noindex, follow
$req->get = array('route' => 'product/search', 'search' => 'x');
$data = array('title' => 'Поиск', 'links' => array());
$c->header($route, $data);
$out = '<html><head><title>x</title></head><body></body></html>';
$c->headerAfter($route, $data, $out);
check(strpos($out, '<meta name="robots" content="noindex, follow" /></head>') !== false, 'search noindex');

// category ItemList + FAQ
$req->get = array('route' => 'product/category', 'path' => '59');
$faq = '&lt;h2&gt;Вопросы&lt;/h2&gt;&lt;div class=&quot;seo-faq&quot;&gt;&lt;h3&gt;Какая высота?&lt;/h3&gt;&lt;p&gt;30 см от пола.&lt;/p&gt;&lt;h3&gt;Есть доставка?&lt;/h3&gt;&lt;p&gt;Да, по России.&lt;/p&gt;&lt;/div&gt;';
$data = array('heading_title' => 'Розетки', 'description' => $faq, 'products' => array(
	array('name' => 'Розетка &amp; рамка', 'href' => 'https://barbax.ru/a?x=1&amp;y=2'), array('name' => 'B', 'href' => 'https://barbax.ru/b')));
$out = '<html><head></head><body></body></html>';
$c->category($route, $data, $out);
$ld = lds($out);
check(count($ld) === 2 && $ld[0]['@type'] === 'ItemList' && $ld[0]['numberOfItems'] === 2, 'ItemList');
check($ld[0]['itemListElement'][0]['name'] === 'Розетка & рамка' && $ld[0]['itemListElement'][0]['url'] === 'https://barbax.ru/a?x=1&y=2', 'ItemList decoded');
check($ld[1]['@type'] === 'FAQPage' && count($ld[1]['mainEntity']) === 2 && $ld[1]['mainEntity'][1]['acceptedAnswer']['text'] === 'Да, по России.', 'FAQPage');
check(strpos($out, '</script>' . "\n" . '</head>') !== false, 'injected before </head>');

// page 3 ItemList positions continue
$req->get = array('route' => 'product/category', 'path' => '59', 'page' => '3', 'limit' => '2');
$out = '<head></head>';
$c->category($route, $data, $out);
$ld = lds($out);
check($ld[0]['itemListElement'][0]['position'] === 5 && count($ld) === 1, 'ItemList offset, no FAQ on page 3');

// home: Organization, WebSite+SearchAction, Store
$req->get = array();
$data = array();
$out = '<head></head>';
$c->home($route, $data, $out);
$ld = lds($out);
$types = array_map(function ($x) { return $x['@type']; }, $ld);
check($types === array('Organization', 'WebSite', 'Store'), 'home types ' . implode(',', $types));
check(strpos($ld[1]['potentialAction']['target']['urlTemplate'], '{search_term_string}') !== false, 'SearchAction template');
check($ld[2]['address']['addressLocality'] === 'Москва' && $ld[0]['logo'] === 'https://barbax.ru/image/catalog/logo.png', 'address/logo');

// no FAQ block -> nothing injected; output without </head> gets markup appended
check(ControllerExtensionBarbaxSeo::faqItems('<p>no faq</p>') === array(), 'no faq');
check(ControllerExtensionBarbaxSeo::inject('abc', '') === 'abc', 'empty inject');
$out = 'abc';
$data = array('description' => '<div class="seo-faq"><h3>Q</h3><p>A &lt;/script&gt;</p></div>');
$c->product($route, $data, $out);
check(substr_count($out, '</script>') === 1 && strpos($out, 'abc<script') === 0, 'no tag leaks into JSON, appended');

// route meta for contacts (title/description/H1), noindex on the manufacturer list, filters keep their tags
$reg['config']->v['barbax_seo_route_meta'] = array('information/contact' => array('title' => 'Контакты Barbax', 'description' => 'Адрес', 'h1' => 'Контакты'));
$req->get = array('route' => 'information/contact');
$data = array('title' => 'Связаться с нами', 'description' => '', 'links' => array());
$c->header($route, $data);
check($data['title'] === 'Контакты Barbax' && $data['description'] === 'Адрес' && $data['links'][0]['href'] === 'https://barbax.ru/contacts', 'contact route meta');
$view = array('heading_title' => 'Связаться с нами');
$c->headingBefore($route, $view);
check($view['heading_title'] === 'Контакты', 'contact h1');
$req->get = array('route' => 'product/manufacturer');
$data = array('title' => 'Производители', 'links' => array());
$c->header($route, $data);
check($data['barbax_robots'] === 'noindex, follow', 'manufacturer list noindex');
$req->get = array('route' => 'product/category', 'path' => '59', 'filter_ocfilter' => 'm:1');
$data = array('title' => 'Фильтр', 'links' => array(array('href' => 'x', 'rel' => 'canonical')));
$c->header($route, $data);
check($data['links'][0]['href'] === 'x', 'filter page keeps its own canonical');

// sitemap: one <url> per address (first = with image), no index.php?route=, no redirected brand pages, home added
$xml = '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
     . '<url>  <loc>https://barbax.ru/p1</loc>  <image:image><image:loc>i.jpg</image:loc></image:image></url>'
     . '<url>  <loc>https://barbax.ru/cat</loc>  <priority>0.7</priority></url>'
     . '<url>  <loc>https://barbax.ru/p1</loc>  <priority>1.0</priority></url>'
     . '<url>  <loc>https://barbax.ru/index.php?route=product/category&amp;path=24_159_181</loc></url>'
     . '<url>  <loc>https://barbax.ru/werkel</loc></url><url>  <loc>https://barbax.ru/werkel-official</loc></url>'
     . '<url>  <loc>https://barbax.ru/o_kompanii</loc></url></urlset>';
$reg['response']->out = $xml;
$o = null;
check($c->sitemap($route, $data, $o) === null, 'sitemap handler returns null');
$clean = $reg['response']->out;
preg_match_all('#<loc>(.*?)</loc>#', preg_replace('#<image:loc>.*?</image:loc>#', '', $clean), $m);
check($m[1] === array('https://barbax.ru/', 'https://barbax.ru/p1', 'https://barbax.ru/cat', 'https://barbax.ru/o_kompanii'), 'sitemap deduplicated: ' . implode(' ', $m[1]));
check(strpos($clean, '<image:loc>i.jpg</image:loc>') !== false && strpos($clean, '<?xml') === 0 && substr($clean, -9) === '</urlset>', 'sitemap keeps image entry and envelope');
$dom = new DOMDocument();
check(@$dom->loadXML(str_replace('<image:', '<x', str_replace('</image:', '</x', $clean))) !== false, 'sitemap is well-formed XML');
check(ControllerExtensionBarbaxSeo::cleanSitemap('<urlset></urlset>', 'https://barbax.ru/') === '<urlset></urlset>', 'empty sitemap untouched');
// alt for images inside the page text (information/category view after): only the description fragment changes
$a = ControllerExtensionBarbaxSeo::fillAlt('<p><img src="a.jpg"><img src="b.jpg" alt=""/><img alt="есть" src="c.jpg"></p>', 'Обзор "А"');
check($a === '<p><img src="a.jpg" alt="Обзор &quot;А&quot;"><img src="b.jpg" alt="Обзор &quot;А&quot; — фото 2"/><img alt="есть" src="c.jpg"></p>', 'fillAlt: ' . $a);
$data = array('heading_title' => 'Обзор', 'description' => '<img src="x.jpg">');
$out = '<html><head></head><body><img src="logo.png"><div><img src="x.jpg"></div></body></html>';
$c->information($route, $data, $out);
check(strpos($out, '<img src="logo.png">') !== false && strpos($out, '<img src="x.jpg" alt="Обзор">') !== false, 'alt only inside description');

// meta template for products/categories added later with empty meta_title/meta_description
$products->rows[7] = array('name' => 'Розетка с USB &quot;Type-C&quot; (белый)', 'model' => 'W1171701', 'meta_title' => '', 'meta_description' => '');
$products->rows[8] = array('name' => 'Выключатель', 'model' => 'W1', 'meta_title' => 'Свой title', 'meta_description' => '');
$req->get = array('route' => 'product/product', 'product_id' => '7');
$data = array('title' => 'Розетка с USB &quot;Type-C&quot; (белый)', 'description' => '', 'links' => array());
$c->header($route, $data);
check($data['title'] === 'Розетка с USB &quot;Type-C&quot; (белый) Werkel W1171701 — купить в Barbax', 'product meta template title: ' . $data['title']);
$d = html_entity_decode($data['description'], ENT_QUOTES, 'UTF-8');
check(strpos($d, 'артикул W1171701') !== false && mb_strlen($d, 'UTF-8') <= 160 && strpos($d, 'России') !== false, 'product meta template description: ' . $d);
$req->get = array('route' => 'product/product', 'product_id' => '8');
$data = array('title' => 'Свой title', 'description' => '', 'links' => array());
$c->header($route, $data);
check($data['title'] === 'Свой title' && $data['description'] !== '', 'own meta_title kept, only empty description filled');
$req->get = array('route' => 'product/category', 'path' => '24_59');
$data = array('title' => 'Розетки', 'description' => 'desc', 'links' => array());
$c->header($route, $data);
check($data['title'] === 'Розетки' && $data['description'] === 'desc', 'category with meta untouched');
$categories->rows[60] = array('name' => 'Новая серия рамок Werkel Gallant очень длинное название для проверки обрезки', 'meta_title' => '', 'meta_description' => '');
$req->get = array('route' => 'product/category', 'path' => '24_60');
$data = array('title' => '', 'description' => '', 'links' => array());
$c->header($route, $data);
check(mb_strlen($data['title'], 'UTF-8') <= 70 && substr($data['title'], -9) === ' | Barbax' && strpos($data['title'], 'Werkel Werkel') === false, 'long category title cut: ' . $data['title']);
foreach (array(array('product', 'Рамка', 'W0011'), array('product', str_repeat('Оченьдлинноеслово', 8), ''), array('category', 'Кабель', '')) as $t) {
	list($tt, $dd) = ControllerExtensionBarbaxSeo::metaTemplate($t[0], $t[1], $t[2]);
	check(mb_strlen($tt, 'UTF-8') <= 70 && mb_strlen($dd, 'UTF-8') <= 160 && $tt !== '' && $dd !== '', 'metaTemplate limits: ' . $tt . ' / ' . mb_strlen($dd, 'UTF-8'));
}

// live price/stock in product meta descriptions of the package ("Цена N ₽, <stock>." from the crawl)
$pkg = 'Розетка Werkel W1171701 белая. Цена 5 675 ₽, в наличии. Доставка по России.';
$rp = function ($p, $q, $s) use ($pkg) { return ControllerExtensionBarbaxSeo::replacePrice($pkg, $p, $q, $s); };
check($rp(5675, 3, 'В наличии') === $pkg, 'live price: unchanged when price/stock match');
check($rp(6120.4, 0, 'Предзаказ') === 'Розетка Werkel W1171701 белая. Цена 6 120 ₽, предзаказ. Доставка по России.', 'live price: new price and status');
check($rp(980, 0, '') === 'Розетка Werkel W1171701 белая. Цена 980 ₽, под заказ. Доставка по России.', 'live price: empty status');
check($rp(0, 5, 'В наличии') === 'Розетка Werkel W1171701 белая. Доставка по России.', 'live price: zero price drops the phrase');
check($rp(1234567, 1, '') === 'Розетка Werkel W1171701 белая. Цена 1 234 567 ₽, в наличии. Доставка по России.', 'live price: thousands');
check(ControllerExtensionBarbaxSeo::replacePrice('Цена 100 ₽, мало.', 50, 0, 'Нет в наличии') === 'Цена 50 ₽, нет в наличии.', 'live price: phrase at the end');
check(ControllerExtensionBarbaxSeo::replacePrice('Без цены.', 50, 0, '') === 'Без цены.', 'live price: no phrase, no change');
check(ControllerExtensionBarbaxSeo::replacePrice('Цена 100 ₽, мало.', 7, 0, '$1 &amp; "x"') === 'Цена 7 ₽, $1 &amp;amp; &quot;x&quot;.', 'live price: status escaped, no backreference');
$req->get = array('route' => 'product/product', 'product_id' => '11');
$products->rows[11] = array('name' => 'Розетка', 'meta_title' => 't', 'meta_description' => 'd', 'price' => '5675.0000', 'special' => '4990.0000',
                            'tax_class_id' => 0, 'quantity' => 0, 'stock_status' => 'Под заказ');
$data = array('title' => 't', 'description' => $pkg, 'links' => array());
$c->header($route, $data);
check($data['description'] === 'Розетка Werkel W1171701 белая. Цена 4 990 ₽, под заказ. Доставка по России.', 'live price via header (special): ' . $data['description']);
$reg['config']->v['config_tax'] = 1;
$products->rows[11] = array('name' => 'Розетка', 'meta_title' => 't', 'meta_description' => 'd', 'price' => '1000', 'special' => null,
                            'tax_class_id' => 9, 'quantity' => 4, 'stock_status' => 'Нет в наличии');
$data = array('title' => 't', 'description' => $pkg, 'links' => array());
$c->header($route, $data);
check(strpos($data['description'], 'Цена 1 200 ₽, в наличии.') !== false, 'live price via header (tax, quantity > 0): ' . $data['description']);
$reg['config']->v['config_customer_price'] = 1;
$data = array('title' => 't', 'description' => $pkg, 'links' => array());
$c->header($route, $data);
check(strpos($data['description'], 'Цена') === false, 'live price: hidden for guests -> phrase removed');
unset($reg['config']->v['config_customer_price'], $reg['config']->v['config_tax']);

$real = getenv('BARBAX_SITEMAP_SAMPLE');
if ($real && is_file($real)) {
	$r = ControllerExtensionBarbaxSeo::cleanSitemap(file_get_contents($real), 'https://barbax.ru/');
	preg_match_all('#<loc>(.*?)</loc>#', preg_replace('#<image:loc>.*?</image:loc>#', '', $r), $m);
	check(count($m[1]) === count(array_unique($m[1])), 'real sitemap: ' . count($m[1]) . ' unique addresses');
}

echo $fail ? "$fail check(s) failed\n" : "all checks passed\n";
exit($fail ? 1 : 0);
