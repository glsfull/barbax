<?php echo $header; ?><?php echo $column_left; ?> 
<div id="content">
  <div class="page-header">
    <div class="container-fluid">
      <h1><?php echo $data['title']; ?></h1>
      <ul class="breadcrumb">
        <?php foreach ($breadcrumbs as $bread) { ?> 
			<?php if($bread['href']) { ?> 
				<li><a href="<?php echo $bread['href'];?>"><?php echo $bread['text'];?></a></li>
			<?php} else { ?>
				<li> <?php echo $bread['text'];?></li>
			<?php } ?>
        <?php } ?>
      </ul>
      <div class="pull-right">
        <a href="javascript://" onclick="window.history.back();" data-toggle="tooltip" title="" class="btn btn-primary">
          <i class="fa fa-arrow-left"></i>
        </a>
		
        <a href="<?php echo $log_link; ?>" data-toggle="tooltip" title="" class="btn btn-warning"
           data-original-title="Log">
          <i class="fa fa-book"></i>
        </a>
		
		<a href="<?php echo $setting_link; ?>" data-toggle="tooltip" title="" class="btn btn-default"
           data-original-title="<?php echo $cron_settings; ?>">
          <i class="fa fa-gear"></i>
        </a>
		
      </div>
      
		
		
      </div>
    </div>
	
	
	<?php if ($task_id && !empty($jobs) ) { ?>
    <form class="form-horizontal" id="form" method="POST">
    <div class="container-fluid">
      

      <div class="panel panel-default">
        <div class="panel-heading">
          <h3 class="panel-title"><i class="fa fa-list"></i> <?php echo $cron_objects; ?></h3>
        </div>
          <div class="table-responsive">
		   
            <table class="table table-bordered table-hover">
              <thead>
              <tr>
                <td style="width: 1px;" class="text-center">id</td>
                <td class="text-center"><?php echo $cron_object;?></td>
                <td class=""><?php echo $cron_lang;?></td>
                <td class=""><?php echo $cron_status;?></td>
                <td class=""><?php echo $cron_trying;?></td>
              </tr>
              </thead>
              <tbody>
              
              <?php foreach ($jobs as $job) { ?> 
              <tr>
                <td class="text-center"><?php echo $job['id'];?></td>
                <td class="left"><?php (if $job['object_id']) { ?> <a href="<?php echo $job['object_id']; ?>"><?php echo $job['name']; ?></a> <?php } else { ?> <?php echo $cron_create;?> <?php } ?></td>
                <td class="left"><?php if($job['lang']) {?><?php echo $job['lang'];?> <?php } else { ?> <?php echo $cron_default; ?> <?php } ?></td>
                <td class="left"><?php echo $statuses[ $job['status'] ]; ?></td>
				<td class="center">  <?php echo $job['trying']; ?></span>  </td>
                
              </tr>
              <?php } ?>
              
              </tbody>
            </table>
			
			
          </div>
        </div>
		
		<div class="row">
		  <div class="col-sm-6 text-left"><?php echo $pagination; ?></div>
		  <div class="col-sm-6 text-right"><?php echo $results; ?></div>
		</div>
		
    </div>
	
    </form>

	
	<?php } else { ?>
		<div class="container-fluid">
			<div class="alert alert-danger">
					<p> <i class="fa fa-info-circle"></i> Error </p>
			</div>

		</div>
	
	<?php } ?>
  </div>
  <style>
  span[data-toggle="tooltip"]:after {
    font-family: FontAwesome;
    color: #1E91CF;
    content: "\f059";
    margin-left: 4px;
  }
  </style>
<?php echo $footer; ?> 
</div>