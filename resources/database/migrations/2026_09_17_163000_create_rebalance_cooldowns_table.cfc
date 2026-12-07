component {

  function up( schema, qb ) {
    schema.create( "rebalance_cooldowns", function( table ) {
      table.string( "service_name", 255 );
      table.timestamp( "rebalanced_at" );
      table.primaryKey( "service_name" );
    } );
  }

  function down( schema, qb ) {
    schema.drop( "rebalance_cooldowns" );
  }
}