import LetterGlitch from './LetterGlitch';

const FullscreenLoader = () => {
    return (
        <div className='relative top-0 left-0 w-screen h-screen overflow-hidden'>
            <LetterGlitch
                glitchSpeed={10}
                centerVignette={true}
                outerVignette={true}
                smooth={true}
            />
            <p className='absolute font-semibold text-white text-[80px] top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 z-10'>Loading...</p>
        </div>
    )
}

export default FullscreenLoader;