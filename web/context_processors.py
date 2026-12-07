import os

def brand_context(request):
    """
    Provide branding information to all templates.
    """
    # Use the variant determined by VariantMiddleware. Fallback to ENV if not present.
    variant = getattr(request, 'app_variant', os.getenv('APP_VARIANT', 'hiv_plus'))
    
    if variant == 'hiv_plus':
        return {
            'app_variant': variant,
            'brand_name': 'GetLovePlus',
            'brand_domain': 'getloveplus.online',
            'brand_primary': 'pink-600',
            'brand_primary_hover': 'pink-700',
            'brand_primary_hex': '#FF0080',
            'brand_gradient': 'from-pink-600 to-purple-800',
            'brand_logo': 'images/hiv-icon.png',
            'brand_safety_email': os.getenv('SAFETY_CONTACT_EMAIL', 'safety@getloveplus.com'),
            'brand_support_email': os.getenv('HIV_PLUS_SUPPORT_EMAIL', 'support@getloveplus.online'),
            'brand_tagline': 'A safe, supportive space for HIV-positive individuals to connect and find meaningful relationships',
            'brand_about': 'We understand that living with HIV comes with unique challenges, especially when it comes to dating and relationships. This platform was created specifically for people like you—to build a community where you can be yourself without fear of judgment.',
        }
    else:
        return {
            'app_variant': variant,
            'brand_name': 'LoveByte',
            'brand_domain': 'lovebyte.online',
            'brand_primary': 'indigo-600',
            'brand_primary_hover': 'indigo-700',
            'brand_primary_hex': '#4F46E5',
            'brand_gradient': 'from-indigo-600 to-teal-800',
            'brand_logo': 'images/diversehearts-icon.svg',
            'brand_safety_email': os.getenv('SAFETY_CONTACT_EMAIL', 'safety@lovebyte.app'),
            'brand_support_email': os.getenv('GENERAL_SUPPORT_EMAIL', 'support@lovebyte.online'),
            'brand_tagline': 'A meaningful space for diverse souls to connect, share experiences, and find love',
            'brand_about': 'Finding someone who truly resonates with your journey can be a path of its own. LoveByte is dedicated to fostering deep connections in a respectful and inclusive environment, helping you find those who appreciate the real you.',
        }
