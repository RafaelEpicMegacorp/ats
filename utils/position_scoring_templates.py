"""
Position-specific scoring templates for dynamic job analysis.
Defines scoring criteria and weights for different job positions.
"""

from typing import Dict, List, Any

class PositionScoringTemplates:
    """Manages scoring templates for different job positions."""
    
    @staticmethod
    def get_position_template(position_type: str) -> Dict[str, Any]:
        """
        Get scoring template for a specific position type.
        
        Args:
            position_type: The classified job position type
            
        Returns:
            Dict containing scoring categories, criteria, and system message
        """
        templates = {
            "QA Engineer": {
                "system_message": "You are an expert technical recruiter specializing in Quality Assurance and Test Engineering roles.",
                "scoring_categories": {
                    "test_automation_experience": "Test automation frameworks and tools expertise",
                    "api_testing_skills": "API testing and validation experience", 
                    "quality_assurance_processes": "QA processes and methodologies knowledge",
                    "automation_tools_expertise": "Proficiency with automation tools (Selenium, Cypress, etc.)",
                    "manual_testing_experience": "Manual testing and exploratory testing skills",
                    "ci_cd_integration": "CI/CD integration and DevOps testing practices",
                    "years_of_experience": "Overall years of QA experience"
                },
                "scoring_criteria": [
                    "Test Automation Experience (25%): 3+ years with automation frameworks (Selenium, Cypress, Playwright)",
                    "API Testing Skills (20%): REST/GraphQL API testing, Postman, automated API validation",
                    "Quality Assurance Processes (15%): Test planning, test case design, bug tracking",
                    "Automation Tools Expertise (15%): Selenium, Cypress, TestNG, Jest, or similar",
                    "Manual Testing Experience (10%): Exploratory testing, usability testing, regression testing", 
                    "CI/CD Integration (10%): Jenkins, GitLab CI, test pipeline integration",
                    "Years of Experience (5%): Minimum 3+ years total QA experience"
                ],
                "key_skills": ["Test Automation", "API Testing", "Selenium", "Cypress", "Quality Assurance", "CI/CD Testing"]
            },
            
            "Frontend Developer": {
                "system_message": "You are an expert technical recruiter specializing in Frontend Development and User Interface roles.",
                "scoring_categories": {
                    "frontend_frameworks": "Modern frontend frameworks expertise (React, Vue, Angular)",
                    "javascript_expertise": "JavaScript/TypeScript proficiency and modern ES6+ features",
                    "ui_ux_experience": "UI/UX design implementation and user experience focus",
                    "responsive_design": "Responsive design and cross-browser compatibility",
                    "state_management": "State management solutions (Redux, Vuex, Context API)",
                    "build_tools": "Build tools and development workflow (Webpack, Vite, etc.)",
                    "years_of_experience": "Overall years of frontend development experience"
                },
                "scoring_criteria": [
                    "Frontend Frameworks (25%): 3+ years with React, Vue, Angular, or similar",
                    "JavaScript Expertise (20%): Advanced JavaScript/TypeScript, ES6+, async programming",
                    "UI/UX Experience (15%): Component design, user experience, accessibility",
                    "Responsive Design (15%): Mobile-first design, CSS Grid, Flexbox, media queries",
                    "State Management (10%): Redux, MobX, Vuex, Context API, or similar",
                    "Build Tools (10%): Webpack, Vite, Parcel, npm/yarn workflows",
                    "Years of Experience (5%): Minimum 3+ years total frontend experience"
                ],
                "key_skills": ["React", "Vue", "Angular", "JavaScript", "TypeScript", "CSS", "HTML", "Responsive Design"]
            },
            
            "Backend Developer": {
                "system_message": "You are an expert technical recruiter specializing in Backend Development and Server-side Engineering roles.",
                "scoring_categories": {
                    "backend_frameworks": "Backend frameworks and server-side technologies",
                    "database_skills": "Database design and management expertise",
                    "api_development": "RESTful API design and development experience",
                    "cloud_devops": "Cloud platforms and DevOps practices",
                    "programming_languages": "Proficiency in backend programming languages",
                    "security_practices": "Security best practices and authentication",
                    "years_of_experience": "Overall years of backend development experience"
                },
                "scoring_criteria": [
                    "Backend Frameworks (25%): 4+ years with Django, Flask, Express, Spring, etc.",
                    "Database Skills (20%): SQL databases, ORM, query optimization, data modeling",
                    "API Development (15%): RESTful APIs, GraphQL, microservices architecture",
                    "Cloud/DevOps (15%): AWS, Docker, Kubernetes, CI/CD pipelines",
                    "Programming Languages (10%): Python, Node.js, Java, Go, or similar",
                    "Security Practices (10%): Authentication, authorization, data protection",
                    "Years of Experience (5%): Minimum 4+ years total backend experience"
                ],
                "key_skills": ["Python", "Django", "Flask", "API Development", "PostgreSQL", "MySQL", "AWS", "Docker"]
            },
            
            "Full Stack Developer": {
                "system_message": "You are an expert technical recruiter specializing in Full Stack Development roles.",
                "scoring_categories": {
                    "frontend_skills": "Frontend technologies and frameworks proficiency",
                    "backend_skills": "Backend development and server-side expertise",
                    "database_management": "Database design and management skills",
                    "api_integration": "API development and integration experience",
                    "deployment_devops": "Deployment and DevOps practices",
                    "full_stack_projects": "End-to-end project development experience",
                    "years_of_experience": "Overall years of full stack development experience"
                },
                "scoring_criteria": [
                    "Frontend Skills (20%): React, Vue, Angular, JavaScript/TypeScript proficiency",
                    "Backend Skills (20%): Server-side frameworks, API development, business logic",
                    "Database Management (15%): SQL/NoSQL databases, data modeling, queries",
                    "API Integration (15%): RESTful APIs, third-party integrations, microservices",
                    "Deployment/DevOps (15%): CI/CD, cloud platforms, containerization",
                    "Full Stack Projects (10%): Complete application development experience",
                    "Years of Experience (5%): Minimum 4+ years total development experience"
                ],
                "key_skills": ["React", "Node.js", "Python", "JavaScript", "API Development", "Databases", "Cloud Platforms"]
            },
            
            "DevOps Engineer": {
                "system_message": "You are an expert technical recruiter specializing in DevOps and Site Reliability Engineering roles.",
                "scoring_categories": {
                    "cloud_platforms": "Cloud platform expertise (AWS, Azure, GCP)",
                    "containerization": "Docker and Kubernetes orchestration skills",
                    "ci_cd_pipelines": "CI/CD pipeline design and automation",
                    "infrastructure_as_code": "Infrastructure as Code (Terraform, CloudFormation)",
                    "monitoring_logging": "System monitoring, logging, and observability",
                    "automation_scripting": "Automation and scripting capabilities",
                    "years_of_experience": "Overall years of DevOps experience"
                },
                "scoring_criteria": [
                    "Cloud Platforms (25%): AWS, Azure, GCP services and architecture",
                    "Containerization (20%): Docker, Kubernetes, container orchestration",
                    "CI/CD Pipelines (15%): Jenkins, GitLab CI, GitHub Actions, automated deployments",
                    "Infrastructure as Code (15%): Terraform, Ansible, CloudFormation",
                    "Monitoring/Logging (15%): Prometheus, Grafana, ELK stack, observability",
                    "Automation/Scripting (5%): Bash, Python, automation frameworks",
                    "Years of Experience (5%): Minimum 3+ years DevOps experience"
                ],
                "key_skills": ["AWS", "Docker", "Kubernetes", "Terraform", "Jenkins", "CI/CD", "Monitoring"]
            },
            
            "Data Engineer": {
                "system_message": "You are an expert technical recruiter specializing in Data Engineering and Big Data roles.",
                "scoring_categories": {
                    "data_processing": "Data processing frameworks and ETL experience",
                    "big_data_tools": "Big data tools and technologies expertise",
                    "database_systems": "Database systems and data warehouse knowledge", 
                    "programming_skills": "Programming languages for data engineering",
                    "cloud_data_platforms": "Cloud-based data platforms and services",
                    "data_modeling": "Data modeling and pipeline architecture",
                    "years_of_experience": "Overall years of data engineering experience"
                },
                "scoring_criteria": [
                    "Data Processing (25%): Apache Spark, Kafka, Airflow, ETL/ELT pipelines",
                    "Big Data Tools (20%): Hadoop, Hive, Presto, data lake technologies",
                    "Database Systems (15%): SQL, NoSQL, data warehouses (Snowflake, Redshift)",
                    "Programming Skills (15%): Python, Scala, Java, SQL proficiency",
                    "Cloud Data Platforms (15%): AWS/GCP/Azure data services",
                    "Data Modeling (5%): Data architecture, schema design, optimization",
                    "Years of Experience (5%): Minimum 3+ years data engineering experience"
                ],
                "key_skills": ["Python", "Apache Spark", "Kafka", "SQL", "AWS", "Data Pipelines", "ETL"]
            },
            
            "Mobile Developer": {
                "system_message": "You are an expert technical recruiter specializing in Mobile Application Development roles.",
                "scoring_categories": {
                    "mobile_platforms": "Mobile platform development experience (iOS/Android)",
                    "programming_languages": "Mobile programming languages proficiency",
                    "framework_experience": "Mobile development frameworks and tools",
                    "app_store_experience": "App store deployment and distribution",
                    "mobile_ui_ux": "Mobile UI/UX design and user experience",
                    "backend_integration": "API integration and backend connectivity",
                    "years_of_experience": "Overall years of mobile development experience"
                },
                "scoring_criteria": [
                    "Mobile Platforms (25%): iOS (Swift) and/or Android (Kotlin/Java) development",
                    "Programming Languages (20%): Swift, Kotlin, Java, Dart proficiency",
                    "Framework Experience (15%): React Native, Flutter, Xamarin, or native tools",
                    "App Store Experience (15%): App deployment, store guidelines, distribution",
                    "Mobile UI/UX (15%): Mobile-first design, responsive layouts, user experience",
                    "Backend Integration (5%): REST APIs, mobile-backend connectivity",
                    "Years of Experience (5%): Minimum 3+ years mobile development experience"
                ],
                "key_skills": ["Swift", "Kotlin", "React Native", "Flutter", "iOS", "Android", "Mobile UI/UX"]
            }
        }
        
        # Return specific template or default to Backend Developer template
        return templates.get(position_type, templates["Backend Developer"])
    
    @staticmethod
    def get_supported_positions() -> List[str]:
        """Get list of all supported position types."""
        return [
            "QA Engineer",
            "Frontend Developer", 
            "Backend Developer",
            "Full Stack Developer",
            "DevOps Engineer",
            "Data Engineer",
            "Mobile Developer"
        ]
    
    @staticmethod
    def get_default_template() -> Dict[str, Any]:
        """Get default template (Backend Developer) for unknown positions."""
        return PositionScoringTemplates.get_position_template("Backend Developer")