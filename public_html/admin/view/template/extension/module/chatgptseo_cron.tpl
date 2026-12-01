<?php echo $header;?><?php echo $column_left;?> 
<div id="content">
  <div class="page-header">
    <div class="container-fluid">
      <h1><?php echo $data['cron_title']; ?></h1>
      <ul class="breadcrumb">
        <?php if(isset($breadcrumbs)) foreach ($breadcrumbs as $bread)  { ?> 
        <li><a href="<?php echo $bread['href'];?>"><?php echo $bread['text'];?></a></li>
        <?php } ?>
      </ul>
      <div class="pull-right">
        <a href="<?php echo $add_link;?>" data-toggle="tooltip" title="" class="btn btn-primary"
           data-original-title="<?php echo $cron_add;?>">
          <i class="fa fa-plus"></i>
        </a>
		
        <a href="<?php echo $log_link;?>" data-toggle="tooltip" title="" class="btn btn-warning"
           data-original-title="Log">
          <i class="fa fa-book"></i>
        </a>
		
		<a href="<?php echo $setting_link;?>" data-toggle="tooltip" title="" class="btn btn-default"
           data-original-title="<?php echo $cron_settings;?>">
          <i class="fa fa-gear"></i>
        </a>
		
		
        <button name="dn_del" type="submit" form="form" data-toggle="tooltip" title="" class="btn btn-danger"
                data-original-title="<?php echo $cron_remove;?>">
          <i class="fa fa-trash-o" aria-hidden="true"></i>
        </button>
      </div>
      <div id="extension">
        <?php if($success) { ?> 
          <div class="alert alert-success">
            <i class="fa fa-info-circle"></i> <?php echo $success;?>
          </div>
          <?php }elseif($error) { ?> 
          <div class="alert alert alert-danger">
            <i class="fa fa-info-circle"></i> <?php echo $error;?>
          </div>
        <?php } ?>
        </div>
		
		<div class="alert alert-info">
			<p> <i class="fa fa-info-circle"></i> <?php echo $cron_text_helper;?> <b> /usr/bin/wget -O - -q -t 1 <?php echo $dir_admin;?>chatgpt_cron.php </b> </p>
		</div>
      </div>
    </div>
	
	
	
    <form class="form-horizontal" id="form" method="POST">
    <div class="container-fluid">
      
      <div class="panel panel-default">
        <div class="panel-heading">
          <h3 class="panel-title"><i class="fa fa-list"></i> <?php echo $cron_projects;?></h3>
        </div>
          <div class="table-responsive">
		   <?php if($tasks) { ?>
            <table class="table table-bordered table-hover">
              <thead>
              <tr>
                <td style="width: 1px;" class="text-center">id</td>
                <td style="width: 1px;" class="text-center"></td>
                <td class=""><?php echo $cron_project_name;?></td>
                <td class=""><?php echo $cron_status;?></td>
                <td class=""><?php echo $cron_progress;?></td>
                <td class="text-right"><?php echo $cron_action;?></td>
              </tr>
              </thead>
              <tbody>
              
              <?php foreach($tasks as $task) { ?> 
              <tr>
                <td class="text-center"><?php echo $task['id'];?></td>
                <td class="text-center"><input type="checkbox" name="dn_id[]" value="<?php echo $task['id'];?>">
                </td>
                <td class="left"><?php echo $task['name'];?></td>
                <td class="left"><?php if($task['status']) { ?> <?php echo $cron_enabled;?> <?php } else { ?> <?php echo $cron_disabled;?> <?php } ?></td>
				<td class="center">  <label> <span data-toggle="tooltip" data-original-title="<?php echo $cron_success;?>"></span> <b><span style="color:darkgreen;"><?php echo $task['worked'];?></span> / <?php echo $task['total'] ;?> </b> </label> <br> <?php echo $task['text'];?>  </td>
                <td class="text-right">
				 <a href="<?php echo $show_link.$task['id'];?>" data-toggle="tooltip" class="btn btn-primary" data-original-title="<?php echo $cron_info;?>">
                   <i class="fa fa-eye" aria-hidden="true"></i>
				 </a>
                 <a href="<?php echo $link_dn.$task['id'];?>" data-toggle="tooltip" class="btn btn-primary" data-original-title="<?php echo $cron_edit;?>">
                   <i class="fa fa-pencil" aria-hidden="true"></i>
				 </a>
                </td>
              </tr>
              <?php } ?>
              
              </tbody>
            </table>
			<?php } ?>
          </div>
        </div>
    </div>
    </form>
  </div>
  <style>
  span[data-toggle="tooltip"]:after {
    font-family: FontAwesome;
    color: #1E91CF;
    content: "\f059";
    margin-left: 4px;
  }
  </style>
<?php echo $footer;?> 
</div>