"""
Vectorization pipeline for projects.
Fetches projects and generates embeddings.
"""
import json
from typing import List, Dict, Optional
from datetime import datetime
from .database import DBConnectionPool
from .embeddings import EmbeddingService
from .logger import get_logger

logger = get_logger()


class ProjectVectorizer:
    """Vectorize projects from database."""
    
    def __init__(self):
        self.db = DBConnectionPool()
        self.embedding_service = EmbeddingService()
        logger.info("Vectorizer initialized")
    
    def fetch_projects(self, limit: Optional[int] = None) -> List[Dict]:
        """Fetch projects from database."""
        query = "SELECT * FROM ai_app.project_summary_prod_sg ORDER BY project_dwid"
        if limit:
            query += f" LIMIT {limit}"
        
        logger.info(f"Fetching projects (limit={limit})")
        projects = self.db.execute_query(query)
        logger.info(f"Fetched {len(projects)} projects")
        return projects
    
    def get_projects_without_embeddings(self, limit: Optional[int] = None) -> List[Dict]:
        """Fetch projects missing embeddings."""
        query = """
            SELECT p.*
            FROM ai_app.project_summary_prod_sg p
            LEFT JOIN ai_app.project_embeddings e 
                ON p.project_dwid = e.project_id 
                AND e.source_table = 'project_summary_prod_sg'
            WHERE e.id IS NULL
            ORDER BY p.project_dwid
        """
        if limit:
            query += f" LIMIT {limit}"
        
        projects = self.db.execute_query(query)
        logger.info(f"Found {len(projects)} projects without embeddings")
        return projects
    
    def create_text_content(self, project: Dict) -> str:
        """Create text content from project for embedding."""
        parts = []
        
        # Add key fields
        if project.get('project_display_name'):
            parts.append(f"Project: {project['project_display_name']}")
        if project.get('project_code'):
            parts.append(f"Code: {project['project_code']}")
        if project.get('property_type'):
            parts.append(f"Type: {project['property_type']}")
        if project.get('property_type_group'):
            parts.append(f"Category: {project['property_type_group']}")
        if project.get('unit_count'):
            parts.append(f"Total Units: {project['unit_count']}")
        if project.get('residential_unit_count'):
            parts.append(f"Residential Units: {project['residential_unit_count']}")
        if project.get('unit_mix_list'):
            parts.append(f"Unit Mix: {project['unit_mix_list']}")
        if project.get('tenure_type'):
            parts.append(f"Tenure: {project['tenure_type']}")
        if project.get('tenure'):
            parts.append(f"Lease: {project['tenure']} years")
        if project.get('address_display_text'):
            parts.append(f"Address: {project['address_display_text']}")
        if project.get('location_display_text'):
            parts.append(f"Location: {project['location_display_text']}")
        if project.get('district_id'):
            parts.append(f"District: {project['district_id']}")
        if project.get('neighborhood_id'):
            parts.append(f"Neighborhood: {project['neighborhood_id']}")
        if project.get('project_description'):
            desc = project['project_description'][:500]  # Limit length
            parts.append(f"Description: {desc}")
        if project.get('expected_occupancy_date'):
            parts.append(f"Expected Occupancy: {project['expected_occupancy_date']}")
        if project.get('project_status'):
            parts.append(f"Status: {project['project_status']}")
        
        return " | ".join(parts) if parts else f"Project {project.get('project_dwid', 'Unknown')}"
    
    def extract_metadata(self, project: Dict) -> Dict:
        """Extract metadata for storage - include all valuable fields."""
        metadata = {}
        
        # Core project info
        mapping = {
            'project_display_name': 'name',
            'project_code': 'code',
            'property_type': 'type',
            'property_type_group': 'type_group',
            'property_group': 'property_group',
            'property_type_groups': 'property_type_groups',
            'project_property_types': 'project_property_types',
            
            # Location
            'district_id': 'district',
            'city_district': 'city_district',
            'neighborhood_id': 'neighborhood',
            'location_display_text': 'location',
            'address_display_text': 'address',
            'street_name_display_text': 'street_name',
            'latitude': 'latitude',
            'longitude': 'longitude',
            'country_code': 'country_code',
            'currency_code': 'currency_code',
            'region_admin_subdistrict_code': 'region_admin_subdistrict_code',
            'region_admin_district_id': 'region_admin_district_id',
            'region_admin_subdistrict_id': 'region_admin_subdistrict_id',
            'city_area_id': 'city_area_id',
            
            # Status & Tenure
            'project_status': 'status',
            'construction_status': 'construction_status',
            'tenure_type': 'tenure',
            'tenure': 'tenure_years',
            'tenure_int': 'tenure_int',
            
            # Units & Building
            'unit_count': 'total_units',
            'residential_unit_count': 'residential_units',
            'commercial_unit_count': 'commercial_units',
            'building_count': 'building_count',
            'unit_mix_list': 'unit_mix_list',
            'trans_unit_mix_list': 'trans_unit_mix_list',
            'num_units_available': 'num_units_available',
            'missing_property_count': 'missing_property_count',
            'missing_residential_unit': 'missing_residential_unit',
            'resident_count': 'resident_count',
            'units_rented_count': 'units_rented_count',
            'owner_to_renter_ratio': 'owner_to_renter_ratio',
            
            # Dates
            'expected_occupancy_date': 'expected_occupancy',
            'expected_occupancy_quarter': 'expected_occupancy_quarter',
            'launch_date': 'launch_date',
            'launch_quarter': 'launch_quarter',
            'build_date': 'build_date',
            'sold_out_date': 'sold_out_date',
            'first_resale_date': 'first_resale_date',
            'earliest_tenure_start_date': 'earliest_tenure_start_date',
            'project_earliest_mop_date': 'project_earliest_mop_date',
            'project_latest_mop_date': 'project_latest_mop_date',
            'est_absd_deadline_quarter': 'est_absd_deadline_quarter',
            'est_absd_deadline_quarter_date': 'est_absd_deadline_quarter_date',
            'project_age': 'project_age',
            
            # Sale Transaction Stats
            'average_sale_transaction_price': 'avg_sale_price',
            'average_sale_transaction_psf': 'avg_sale_psf',
            'min_sale_transaction_price': 'min_sale_price',
            'min_sale_transaction_psf': 'min_sale_psf',
            'max_sale_transaction_price': 'max_sale_price',
            'max_sale_transaction_psf': 'max_sale_psf',
            'sale_value_price': 'sale_value_price',
            'sale_value_psf': 'sale_value_psf',
            'sale_max_value_price': 'sale_max_value_price',
            'sale_max_value_psf': 'sale_max_value_psf',
            'sale_min_value_price': 'sale_min_value_price',
            'sale_min_value_psf': 'sale_min_value_psf',
            'project_sale_value': 'project_sale_value',
            
            # Rent Transaction Stats
            'average_rent_transaction_price': 'avg_rent_price',
            'average_rent_transaction_psf': 'avg_rent_psf',
            'min_rent_transaction_price': 'min_rent_price',
            'min_rent_transaction_psf': 'min_rent_psf',
            'max_rent_transaction_price': 'max_rent_price',
            'max_rent_transaction_psf': 'max_rent_psf',
            'rent_value_price': 'rent_value_price',
            'rent_value_psf': 'rent_value_psf',
            'rent_max_value_price': 'rent_max_value_price',
            'rent_max_value_psf': 'rent_max_value_psf',
            'rent_min_value_price': 'rent_min_value_price',
            'rent_min_value_psf': 'rent_min_value_psf',
            'project_rent_value': 'project_rent_value',
            
            # Sale Listing Stats
            'average_sale_listing_price': 'avg_sale_listing_price',
            'average_sale_listing_psf': 'avg_sale_listing_psf',
            'min_sale_listing_price': 'min_sale_listing_price',
            'min_sale_listing_psf': 'min_sale_listing_psf',
            'max_sale_listing_price': 'max_sale_listing_price',
            'max_sale_listing_psf': 'max_sale_listing_psf',
            
            # Rent Listing Stats
            'average_rent_listing_price': 'avg_rent_listing_price',
            'average_rent_listing_psf': 'avg_rent_listing_psf',
            'min_rent_listing_price': 'min_rent_listing_price',
            'min_rent_listing_psf': 'min_rent_listing_psf',
            'max_rent_listing_price': 'max_rent_listing_price',
            'max_rent_listing_psf': 'max_rent_listing_psf',
            
            # Transaction Counts
            'average_monthly_sale_transaction_count': 'avg_monthly_sale_txn_count',
            'average_monthly_rent_transaction_count': 'avg_monthly_rent_txn_count',
            'current_month_sale_transaction_count': 'current_month_sale_txn_count',
            'current_month_rent_transaction_count': 'current_month_rent_txn_count',
            'last_month_sale_transaction_count': 'last_month_sale_txn_count',
            'last_month_rent_transaction_count': 'last_month_rent_txn_count',
            'last_30_days_sale_transaction_count': 'last_30_days_sale_txn_count',
            'last_30_days_rent_transaction_count': 'last_30_days_rent_txn_count',
            'last_30_days_sale_residential_transaction_count': 'last_30_days_sale_res_txn_count',
            'last_30_days_rent_residential_transaction_count': 'last_30_days_rent_res_txn_count',
            'last_30_days_sale_commercial_transaction_count': 'last_30_days_sale_com_txn_count',
            'last_30_days_rent_commercial_transaction_count': 'last_30_days_rent_com_txn_count',
            
            # Listing Counts
            'current_month_sale_listing_count': 'current_month_sale_listing_count',
            'current_month_rent_listing_count': 'current_month_rent_listing_count',
            'last_month_sale_listing_count': 'last_month_sale_listing_count',
            'last_month_rent_listing_count': 'last_month_rent_listing_count',
            'last_30_days_sale_listing_count': 'last_30_days_sale_listing_count',
            'last_30_days_rent_listing_count': 'last_30_days_rent_listing_count',
            
            # Yield & Trends
            'average_monthly_rent_yield': 'avg_monthly_rent_yield',
            'median_monthly_rent_yield': 'median_monthly_rent_yield',
            'min_monthly_rent_yield': 'min_monthly_rent_yield',
            'max_monthly_rent_yield': 'max_monthly_rent_yield',
            'sale_monthly_value_percent_change': 'sale_monthly_pct_change',
            'sale_yearly_value_percent_change': 'sale_yearly_pct_change',
            'rent_monthly_value_percent_change': 'rent_monthly_pct_change',
            'rent_yearly_value_percent_change': 'rent_yearly_pct_change',
            
            # Last 1 Year Stats
            'last_1_year_average_sale_transaction_psf': 'last_1yr_avg_sale_psf',
            'last_1_year_max_sale_transaction_psf': 'last_1yr_max_sale_psf',
            'last_1_year_min_sale_transaction_psf': 'last_1yr_min_sale_psf',
            'last_1_year_average_rent_transaction_psf': 'last_1yr_avg_rent_psf',
            'last_1_year_max_rent_transaction_psf': 'last_1yr_max_rent_psf',
            'last_1_year_min_rent_transaction_psf': 'last_1yr_min_rent_psf',
            
            # Launch & Building Details
            'max_launch_price': 'max_launch_price',
            'max_launch_psf': 'max_launch_psf',
            'min_launch_price': 'min_launch_price',
            'min_launch_psf': 'min_launch_psf',
            'building_height': 'building_height',
            'max_floor_count': 'max_floor_count',
            'land_size_sqft': 'land_size_sqft',
            'land_gross_plot_ratio': 'land_gross_plot_ratio',
            'land_max_gfa': 'land_max_gfa',
            'total_sellable_floor_area_sqft': 'total_sellable_floor_area_sqft',
            'max_gross_floor_area_sqft': 'max_gross_floor_area_sqft',
            'max_gross_floor_area_sqm': 'max_gross_floor_area_sqm',
            'min_gross_floor_area_sqft': 'min_gross_floor_area_sqft',
            'min_gross_floor_area_sqm': 'min_gross_floor_area_sqm',
            
            # Buyer Profile
            'buyer_profile_sg_percent': 'buyer_profile_sg_percent',
            'buyer_profile_pr_percent': 'buyer_profile_pr_percent',
            'buyer_profile_foreigner_percent': 'buyer_profile_foreigner_percent',
            'buyer_profile_company_percent': 'buyer_profile_company_percent',
            
            # Other
            'slug': 'slug',
            'is_new': 'is_new',
            'show_sold_status': 'show_sold_status',
            'expected_revenue': 'expected_revenue',
            'gain_excluding_cost': 'gain_excluding_cost',
            'launch_date_source': 'launch_date_source'
        }
        
        # Add all non-null values to metadata
        for src, dest in mapping.items():
            if src in project and project[src] is not None:
                metadata[dest] = str(project[src])
        
        return metadata
    
    def store_embedding(self, project_id: str, text_content: str, embedding: List[float], metadata: Dict) -> bool:
        """Store embedding in database."""
        try:
            embedding_str = '[' + ','.join(map(str, embedding)) + ']'
            
            query = """
                INSERT INTO ai_app.project_embeddings 
                    (project_id, source_table, text_content, embedding, metadata)
                VALUES ($1, $2, $3, $4::vector(384), $5::jsonb)
                ON CONFLICT (project_id, source_table) 
                DO UPDATE SET 
                    text_content = EXCLUDED.text_content,
                    embedding = EXCLUDED.embedding,
                    metadata = EXCLUDED.metadata,
                    updated_at = CURRENT_TIMESTAMP
            """
            
            params = [project_id, 'project_summary_prod_sg', text_content, embedding_str, json.dumps(metadata)]
            self.db.execute_query(query, params)
            return True
            
        except Exception as e:
            logger.error(f"Error storing embedding for {project_id}: {e}")
            return False
    
    def vectorize(self, projects: List[Dict], batch_size: int = 10) -> Dict:
        """Vectorize projects."""
        start_time = datetime.now()
        stats = {'total': len(projects), 'successful': 0, 'failed': 0, 'skipped': 0}
        
        logger.info(f"Starting vectorization of {len(projects)} projects")
        
        for i in range(0, len(projects), batch_size):
            batch = projects[i:i + batch_size]
            logger.info(f"Batch {i//batch_size + 1}/{(len(projects)-1)//batch_size + 1}")
            
            for project in batch:
                try:
                    project_id = project.get('project_dwid')
                    if not project_id:
                        logger.warning(f"Project missing project_dwid")
                        stats['skipped'] += 1
                        continue
                    
                    # Create text and generate embedding
                    text_content = self.create_text_content(project)
                    embedding = self.embedding_service.generate_embedding(text_content)
                    metadata = self.extract_metadata(project)
                    
                    # Store
                    if self.store_embedding(project_id, text_content, embedding, metadata):
                        stats['successful'] += 1
                        logger.info(f"✓ Vectorized {project_id} ({stats['successful']}/{len(projects)})")
                    else:
                        stats['failed'] += 1
                        
                except Exception as e:
                    logger.error(f"Error processing project {project.get('project_dwid', 'unknown')}: {e}")
                    stats['failed'] += 1
        
        duration = (datetime.now() - start_time).total_seconds()
        
        logger.info("\n" + "="*60)
        logger.info("VECTORIZATION COMPLETE")
        logger.info("="*60)
        logger.info(f"Total: {stats['total']}")
        logger.info(f"Successful: {stats['successful']}")
        logger.info(f"Failed: {stats['failed']}")
        logger.info(f"Skipped: {stats['skipped']}")
        logger.info(f"Duration: {duration:.2f}s")
        logger.info(f"Average: {duration/len(projects):.2f}s/project")
        logger.info("="*60)
        
        return stats


def main():
    """CLI entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Vectorize projects')
    parser.add_argument('--limit', type=int, help='Limit number of projects')
    parser.add_argument('--all', action='store_true', help='Re-vectorize all projects')
    args = parser.parse_args()
    
    vectorizer = ProjectVectorizer()
    
    if args.all:
        projects = vectorizer.fetch_projects(args.limit)
    else:
        projects = vectorizer.get_projects_without_embeddings(args.limit)
    
    if not projects:
        logger.info("No projects to vectorize")
        return
    
    vectorizer.vectorize(projects)


if __name__ == "__main__":
    main()
