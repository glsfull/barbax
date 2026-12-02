-- Registers the barbax_seo view events (deploy/upload/catalog/controller/extension/barbax/seo.php).
-- Idempotent. Rollback: DELETE FROM oc_event WHERE code = 'barbax_seo';
DELETE FROM oc_event WHERE code = 'barbax_seo';
INSERT INTO oc_event (code, `trigger`, action, status, sort_order) VALUES
('barbax_seo', 'catalog/view/common/header/before', 'extension/barbax/seo/header', 1, 0),
('barbax_seo', 'catalog/view/common/header/after', 'extension/barbax/seo/headerAfter', 1, 0),
('barbax_seo', 'catalog/view/information/contact/before', 'extension/barbax/seo/headingBefore', 1, 0),
('barbax_seo', 'catalog/view/product/special/before', 'extension/barbax/seo/headingBefore', 1, 0),
('barbax_seo', 'catalog/view/product/category/before', 'extension/barbax/seo/categoryBefore', 1, 0),
('barbax_seo', 'catalog/view/product/product/before', 'extension/barbax/seo/modulesBefore', 1, 0),
('barbax_seo', 'catalog/view/information/information/before', 'extension/barbax/seo/modulesBefore', 1, 0),
('barbax_seo', 'catalog/view/common/home/after', 'extension/barbax/seo/home', 1, 0),
('barbax_seo', 'catalog/view/product/category/after', 'extension/barbax/seo/category', 1, 0),
('barbax_seo', 'catalog/view/product/product/after', 'extension/barbax/seo/product', 1, 0),
('barbax_seo', 'catalog/view/information/information/after', 'extension/barbax/seo/information', 1, 0),
('barbax_seo', 'catalog/view/information/contact/after', 'extension/barbax/seo/contact', 1, 0),
('barbax_seo', 'catalog/controller/extension/feed/google_sitemap/after', 'extension/barbax/seo/sitemap', 1, 0);
